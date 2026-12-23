#!/usr/bin/env python3
"""reels_analyzer — local, deterministic reel analysis (MUSE-01).

Stage 1 of the token-saving pipeline: every video is measured by local code
(ffprobe + ffmpeg frame/audio sampling + numpy), never by sending heavy files
to an AI model. Resumable: results are cached by content hash + analyzer
version in a JSONL checkpoint; unchanged files are skipped on re-runs.

Usage:
  reels_analyzer.py inventory ROOT [ROOT...] --out DIR
  reels_analyzer.py analyze --index DIR/REELS_INDEX.json --out DIR [--workers N] [--limit N]
  reels_analyzer.py report --out DIR
"""
import argparse, csv, hashlib, json, math, os, re, resource, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ANALYZER_VERSION = "1.1.0"
ACCOUNT_ID = "MUSE-01"
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv"}
UNKNOWN = "UNKNOWN"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def reel_group_key(path: Path) -> str:
    """Heuristic: same idea, different versions -> same group."""
    stem = path.stem.lower()
    stem = re.sub(r"[-_ ]?(v\d+|final|draft|preview|test|copy|\(\d+\)|r\d+)$", "", stem)
    stem = re.sub(r"[-_ ]?(v\d+|final|draft|preview|test)$", "", stem)
    return f"{path.parent.name.lower()}::{stem}"


def classify(path: Path) -> str:
    s = str(path).lower()
    if "deep-focus" in s or "deep_focus" in s or "language" in s or "english" in s:
        return "language_deep_focus"
    if "astra" in s or "trial" in s or "experiment" in s:
        return "experiment"
    if "balloon" in s or "balon" in s:
        return "balloon"
    if "thunder" in s or "lightning" in s or "رعد" in s:
        return "thunder_lightning"
    if "reel-company" in s or "kharej" in s or "simple-reel" in s:
        return "cultural_kharej_alnas"
    return "other"


def inventory(roots, out: Path):
    files = []
    for root in roots:
        root = Path(root).expanduser()
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                p = Path(dirpath) / fn
                if p.suffix.lower() in VIDEO_EXTS:
                    files.append(p)
    files = sorted(set(files), key=lambda p: str(p))
    print(f"discovered {len(files)} video files", flush=True)
    by_hash, records = {}, []
    groups = {}
    for p in files:
        try:
            digest = sha256_file(p)
            size = p.stat().st_size
        except OSError as e:
            records.append({"path": str(p), "error": str(e)})
            continue
        groups.setdefault(reel_group_key(p), []).append((p, digest))
        rec = {"path": str(p), "sha256": digest, "size_bytes": size,
               "category": classify(p), "duplicate_of": None}
        if digest in by_hash:
            rec["duplicate_of"] = by_hash[digest]
        else:
            by_hash[digest] = str(p)
        records.append(rec)
    # Assign stable IDs: group order by first path; version order by path.
    group_order = sorted(groups.keys(), key=lambda g: str(sorted(groups[g])[0][0]))
    id_by_path = {}
    for gi, g in enumerate(group_order, 1):
        members = sorted(groups[g], key=lambda t: str(t[0]))
        seen_hash = {}
        v = 0
        for p, digest in members:
            if digest in seen_hash:
                id_by_path[str(p)] = seen_hash[digest]  # exact duplicate shares ID
                continue
            v += 1
            vid = f"{ACCOUNT_ID}-R{gi:04d}-V{v:02d}"
            seen_hash[digest] = vid
            id_by_path[str(p)] = vid
    for rec in records:
        rec["video_id"] = id_by_path.get(rec["path"], UNKNOWN)
        rec["account_id"] = ACCOUNT_ID
    out.mkdir(parents=True, exist_ok=True)
    (out / "REELS_INDEX.json").write_text(json.dumps(
        {"account_id": ACCOUNT_ID, "analyzer_version": ANALYZER_VERSION,
         "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
         "discovered": len(records),
         "unique_contents": len(by_hash),
         "groups": len(group_order),
         "records": records}, ensure_ascii=False, indent=1))
    with open(out / "REELS_INDEX.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "account_id", "category", "size_bytes", "sha256", "duplicate_of", "path"])
        for r in records:
            w.writerow([r.get("video_id"), ACCOUNT_ID, r.get("category"), r.get("size_bytes"),
                        r.get("sha256"), r.get("duplicate_of") or "", r["path"]])
    print(f"unique contents {len(by_hash)} groups {len(group_order)} -> {out}")
    return records


def run(cmd, timeout=120):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
             "-of", "json", path], timeout=60)
    if r.returncode != 0:
        return {"probe_error": r.stderr.strip()[:300]}
    d = json.loads(r.stdout)
    fmt, streams = d.get("format", {}), d.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fps = UNKNOWN
    if v.get("avg_frame_rate") and "/" in v["avg_frame_rate"]:
        n, dn = v["avg_frame_rate"].split("/")
        if float(dn):
            fps = round(float(n) / float(dn), 3)
    return {
        "duration_s": round(float(fmt.get("duration", 0)), 3) or UNKNOWN,
        "width": v.get("width", UNKNOWN), "height": v.get("height", UNKNOWN),
        "aspect": (round(v["width"] / v["height"], 4)
                   if v.get("width") and v.get("height") else UNKNOWN),
        "fps": fps, "video_codec": v.get("codec_name", UNKNOWN),
        "pix_fmt": v.get("pix_fmt", UNKNOWN),
        "bitrate_bps": int(fmt["bit_rate"]) if fmt.get("bit_rate") else UNKNOWN,
        "has_audio": a is not None,
        "audio_codec": a.get("codec_name", UNKNOWN) if a else None,
        "audio_sample_rate": int(a["sample_rate"]) if a and a.get("sample_rate") else None,
        "audio_channels": a.get("channels") if a else None,
        "has_subtitle_stream": any(s.get("codec_type") == "subtitle" for s in streams),
    }


_AUDIO_STDERR = {}

def visual_metrics(path, duration, has_audio=True):
    """One ffmpeg pass: gray frames at 2fps 72x128 to stdout, while
    silencedetect+volumedetect run on audio in the same decode."""
    import numpy as np
    W, H, FPS = 72, 128, 2
    if has_audio:
        cmd = ["ffmpeg", "-v", "info", "-threads", "2", "-i", path,
               "-filter_complex",
               f"[0:v]fps={FPS},scale={W}:{H}:flags=fast_bilinear,format=gray[v];"
               "[0:a]silencedetect=noise=-45dB:d=0.4,volumedetect[a]",
               "-map", "[v]", "-f", "rawvideo", "-",
               "-map", "[a]", "-f", "null", "-"]
    else:
        cmd = ["ffmpeg", "-v", "error", "-threads", "2", "-i", path, "-vf",
               f"fps={FPS},scale={W}:{H}:flags=fast_bilinear,format=gray",
               "-f", "rawvideo", "-"]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=180)
    except subprocess.TimeoutExpired:
        return {"visual_error": "timeout"}
    _AUDIO_STDERR[path] = r.stderr.decode("utf-8", "replace")
    frame = W * H
    n = len(r.stdout) // frame
    if n < 2:
        return {"visual_error": f"only {n} frames decoded", "decode_ok": False}
    arr = np.frombuffer(r.stdout[:n * frame], dtype=np.uint8).reshape(n, H, W).astype(np.float32)
    diffs = np.abs(np.diff(arr, axis=0)).mean(axis=(1, 2))  # per 0.5s step
    brightness = arr.mean(axis=(1, 2))
    contrast = arr.std(axis=(1, 2))
    black_ratio = (arr < 16).mean(axis=(1, 2))
    step = 1.0 / FPS
    frozen = diffs < 0.35          # near-identical consecutive samples
    still = diffs < 1.2            # slideshow-like
    cuts = diffs > 28
    # longest frozen run (seconds)
    longest, cur = 0.0, 0.0
    for f in frozen:
        cur = cur + step if f else 0.0
        longest = max(longest, cur)
    frozen_segments, start = [], None
    for i, f in enumerate(frozen):
        if f and start is None:
            start = i * step
        if (not f or i == len(frozen) - 1) and start is not None:
            end = (i + 1) * step
            if end - start >= 1.0:
                frozen_segments.append([round(start, 1), round(end, 1)])
            start = None
    cut_times = [round((i + 1) * step, 1) for i, c in enumerate(cuts) if c]
    scene_lengths, prev = [], 0.0
    for t in cut_times + [n * step]:
        scene_lengths.append(round(t - prev, 2)); prev = t
    return {
        "decode_ok": True,
        "sampled_frames": int(n), "sample_fps": FPS,
        "motion_mean": round(float(diffs.mean()), 3),
        "motion_median": round(float(np.median(diffs)), 3),
        "motion_first_1s": round(float(diffs[:2].mean()), 3) if len(diffs) >= 2 else UNKNOWN,
        "motion_first_3s": round(float(diffs[:6].mean()), 3) if len(diffs) >= 6 else UNKNOWN,
        "frozen_ratio": round(float(frozen.mean()), 4),
        "still_ratio": round(float(still.mean()), 4),
        "longest_frozen_s": round(longest, 2),
        "frozen_segments_ge_1s": frozen_segments[:20],
        "scene_cuts": int(cuts.sum()), "cut_times_s": cut_times[:60],
        "mean_scene_len_s": round(float(np.mean(scene_lengths)), 2) if scene_lengths else UNKNOWN,
        "brightness_mean": round(float(brightness.mean()), 2),
        "brightness_std_over_time": round(float(brightness.std()), 2),
        "contrast_mean": round(float(contrast.mean()), 2),
        "black_frame_ratio": round(float((black_ratio > 0.95).mean()), 4),
        "flicker_index": round(float(np.abs(np.diff(brightness)).mean()), 3),
        "motion_series_0p5s": [round(float(x), 2) for x in diffs],
    }


def audio_metrics(path):
    """Silence segments + loudness via ffmpeg filters (no model)."""
    err = _AUDIO_STDERR.pop(path, None)
    if err is None:
        r = run(["ffmpeg", "-v", "info", "-i", path, "-af",
                 "silencedetect=noise=-45dB:d=0.4,volumedetect", "-f", "null", "-"],
                timeout=180)
        err = r.stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    mean_v = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    max_v = re.search(r"max_volume: (-?[\d.]+) dB", err)
    silences = [[round(s, 2), round(e, 2)] for s, e in zip(starts, ends)]
    return {
        "silence_segments": silences[:40],
        "silence_total_s": round(sum(e - s for s, e in silences), 2),
        "leading_silence_s": round(silences[0][1], 2) if silences and silences[0][0] < 0.05 else 0.0,
        "mean_volume_db": float(mean_v.group(1)) if mean_v else UNKNOWN,
        "max_volume_db": float(max_v.group(1)) if max_v else UNKNOWN,
        "clipping_suspected": bool(max_v and float(max_v.group(1)) >= -0.1),
        "speech_rate_wpm": UNKNOWN, "transcript": UNKNOWN,
        "note": "no local ASR run in stage 1; pronunciation NOT evaluated by code",
    }


def red_flags(rec, tech, vis, aud):
    flags = []
    dur = tech.get("duration_s")
    cat = rec.get("category", "")
    if isinstance(dur, (int, float)):
        if cat.startswith("cultural") and dur < 25:
            flags.append("CULTURAL_UNDER_25S")
        if cat.startswith("language") and dur < 10:
            flags.append("LANGUAGE_UNDER_10S")
    if tech.get("width") not in (1080, UNKNOWN) or tech.get("height") not in (1920, UNKNOWN):
        flags.append(f"NON_1080x1920_{tech.get('width')}x{tech.get('height')}")
    if isinstance(tech.get("fps"), (int, float)) and abs(tech["fps"] - 30) > 1:
        flags.append(f"FPS_NOT_30_{tech['fps']}")
    if "444" in str(tech.get("pix_fmt", "")):
        flags.append("PIX_FMT_444_PHONE_RISK")
    if not tech.get("has_audio"):
        flags.append("NO_AUDIO_TRACK")
    if vis.get("longest_frozen_s", 0) and vis["longest_frozen_s"] > 0.5:
        flags.append(f"FROZEN_GT_0.5S_{vis['longest_frozen_s']}s")
    if vis.get("still_ratio", 0) and vis["still_ratio"] > 0.5:
        flags.append(f"SLIDESHOW_LIKE_STILL_{vis['still_ratio']}")
    if vis.get("black_frame_ratio", 0) and vis["black_frame_ratio"] > 0.02:
        flags.append("BLACK_FRAMES")
    if aud.get("leading_silence_s", 0) and aud["leading_silence_s"] > 0.5:
        flags.append(f"LEADING_SILENCE_{aud['leading_silence_s']}s")
    if aud.get("clipping_suspected"):
        flags.append("AUDIO_CLIPPING_SUSPECTED")
    if tech.get("probe_error") or vis.get("visual_error"):
        flags.append("DECODE_OR_PROBE_ERROR")
    return flags


def technical_score(tech, vis, aud, flags):
    """0-100 for measurable technical/visual-motion/audio-level aspects only.
    Content, hook, pronunciation etc. stay UNKNOWN and cap the verdict."""
    score = 100.0
    score -= min(45, vis.get("still_ratio", 0) * 60)
    score -= min(30, max(0, vis.get("longest_frozen_s", 0) - 0.5) * 6)
    score -= 10 if any("UNDER_" in f for f in flags) else 0
    score -= 12 if "NO_AUDIO_TRACK" in flags else 0
    score -= 8 if aud.get("clipping_suspected") else 0
    score -= min(10, (aud.get("leading_silence_s") or 0) * 6)
    score -= 6 if any(f.startswith("NON_1080") for f in flags) else 0
    score -= 6 if any(f.startswith("PIX_FMT_444") for f in flags) else 0
    score -= 15 if "DECODE_OR_PROBE_ERROR" in flags else 0
    return max(0, round(score, 1))


def analyze_one(rec):
    t0 = time.time()
    path = rec["path"]
    tech = probe(path)
    vis = visual_metrics(path, tech.get("duration_s"), tech.get("has_audio", False)) if not tech.get("probe_error") else {}
    aud = audio_metrics(path) if tech.get("has_audio") else {"note": "no audio track"}
    flags = red_flags(rec, tech, vis, aud)
    return {
        "video_id": rec["video_id"], "account_id": ACCOUNT_ID,
        "category": rec.get("category"), "path": path, "sha256": rec["sha256"],
        "size_bytes": rec.get("size_bytes"),
        "analyzer_version": ANALYZER_VERSION,
        "technical": tech, "visual": vis, "audio": aud,
        "red_flags": flags,
        "technical_score_100": technical_score(tech, vis, aud, flags),
        "content_scores": "UNKNOWN_NOT_EVALUATED_BY_CODE",
        "tools_used": ["ffprobe", "ffmpeg(fps/scale/gray frame-diff)",
                       "ffmpeg(silencedetect,volumedetect)", "numpy"],
        "runtime_s": round(time.time() - t0, 2),
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    }


def probe_all(index_path: Path, out: Path, workers: int):
    idx = json.loads(index_path.read_text())
    uniq, seen = [], set()
    for r in idx["records"]:
        if r.get("sha256") and r["sha256"] not in seen:
            seen.add(r["sha256"]); uniq.append(r)
    def one(r):
        t = probe(r["path"])
        return {"video_id": r["video_id"], "account_id": ACCOUNT_ID,
                "category": r.get("category"), "sha256": r["sha256"],
                "size_bytes": r.get("size_bytes"), "technical": t}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(one, uniq))
    results.sort(key=lambda d: d["video_id"])
    (out / "analysis").mkdir(parents=True, exist_ok=True)
    (out / "analysis" / "technical_all.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1))
    print(f"probe_all {len(results)}")
    return results


def analyze(index_path: Path, out: Path, workers: int, limit: int, sample: int = 0):
    idx = json.loads(index_path.read_text())
    uniq, seen = [], set()
    for r in idx["records"]:
        if r.get("sha256") and r["sha256"] not in seen:
            seen.add(r["sha256"]); uniq.append(r)
    if sample and sample < len(uniq):
        import random
        from collections import defaultdict
        rng = random.Random(20261222)
        by_cat = defaultdict(list)
        for r in uniq:
            by_cat[r.get("category", "other")].append(r)
        picked = []
        for cat, items in by_cat.items():
            k = max(3, round(sample * len(items) / len(uniq)))
            picked += rng.sample(items, min(k, len(items)))
        uniq = sorted(picked, key=lambda r: r["video_id"])[:sample]
        (out / "analysis").mkdir(parents=True, exist_ok=True)
        (out / "analysis" / "sample_ids.json").write_text(json.dumps(
            {"seed": 20261222, "method": "stratified by category, proportional",
             "video_ids": [r["video_id"] for r in uniq]}, indent=1))
    if limit:
        uniq = uniq[:limit]
    ckpt = out / "analysis" / "checkpoint.jsonl"
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if ckpt.exists():
        for line in ckpt.read_text().splitlines():
            try:
                d = json.loads(line)
                if d.get("analyzer_version") == ANALYZER_VERSION:
                    done[d["sha256"]] = d
            except json.JSONDecodeError:
                pass
    todo = [r for r in uniq if r["sha256"] not in done]
    print(f"unique {len(uniq)} cached {len(uniq)-len(todo)} todo {len(todo)}", flush=True)
    results = list(done.values())
    with open(ckpt, "a") as cf, ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(analyze_one, r): r for r in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                res = fut.result()
            except Exception as e:  # keep going, record failure
                r = futs[fut]
                res = {"video_id": r["video_id"], "account_id": ACCOUNT_ID,
                       "path": r["path"], "sha256": r["sha256"],
                       "analyzer_version": ANALYZER_VERSION,
                       "error": f"{type(e).__name__}: {e}", "red_flags": ["ANALYZER_EXCEPTION"]}
            cf.write(json.dumps(res, ensure_ascii=False) + "\n"); cf.flush()
            results.append(res)
            if i % 50 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    results.sort(key=lambda d: d["video_id"])
    (out / "analysis" / "all_videos.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1))
    print(f"analyzed total {len(results)} -> {out}/analysis/all_videos.json")
    return results


def report(out: Path):
    results = json.loads((out / "analysis" / "all_videos.json").read_text())
    ok = [r for r in results if not r.get("error")]
    # QUALITY_SCORES.csv — only measured sections get numbers.
    with open(out / "QUALITY_SCORES.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "category", "duration_s", "resolution", "fps",
                    "technical_score_100", "still_ratio", "longest_frozen_s",
                    "motion_mean", "scene_cuts", "leading_silence_s",
                    "mean_volume_db", "red_flags", "hook", "pronunciation",
                    "script", "verdict"])
        for r in ok:
            t, v, a = r["technical"], r["visual"], r["audio"]
            verdict = ("REJECT_RED_FLAG" if r["red_flags"] else
                       "NEEDS_HUMAN_AND_ASR_REVIEW")
            w.writerow([r["video_id"], r["category"], t.get("duration_s"),
                        f"{t.get('width')}x{t.get('height')}", t.get("fps"),
                        technical_score(t, v, a, r["red_flags"]), v.get("still_ratio"),
                        v.get("longest_frozen_s"), v.get("motion_mean"),
                        v.get("scene_cuts"), a.get("leading_silence_s"),
                        a.get("mean_volume_db"), ";".join(r["red_flags"]),
                        UNKNOWN, UNKNOWN, UNKNOWN, verdict])
    # ERROR_DATABASE.json — aggregated, evidence-linked.
    from collections import Counter, defaultdict
    counter, examples = Counter(), defaultdict(list)
    for r in ok:
        for fl in r["red_flags"]:
            key = re.sub(r"_(\d[\d.]*s?|\d+x\d+)$", "", fl)
            counter[key] += 1
            if len(examples[key]) < 5:
                examples[key].append(r["video_id"])
    errors = [{"error_id": f"ERR-{i:03d}", "code": k, "count": c,
               "share_of_analyzed": round(c / max(1, len(ok)), 4),
               "example_video_ids": examples[k]}
              for i, (k, c) in enumerate(counter.most_common(), 1)]
    (out / "ERROR_DATABASE.json").write_text(json.dumps(
        {"account_id": ACCOUNT_ID, "analyzed": len(ok), "errors": errors},
        ensure_ascii=False, indent=1))
    for r in ok: r["technical_score_100"] = technical_score(r["technical"], r["visual"], r["audio"], r["red_flags"])
    scores = sorted(r["technical_score_100"] for r in ok)
    summary = {
        "analyzed": len(ok), "failed": len(results) - len(ok),
        "technical_score_median": scores[len(scores)//2] if scores else UNKNOWN,
        "with_red_flags": sum(1 for r in ok if r["red_flags"]),
        "top_errors": errors[:10],
        "best5_technical": [r["video_id"] for r in sorted(ok, key=lambda r: -r["technical_score_100"])[:5]],
        "worst5_technical": [r["video_id"] for r in sorted(ok, key=lambda r: r["technical_score_100"])[:5]],
    }
    (out / "analysis" / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("inventory"); p.add_argument("roots", nargs="+"); p.add_argument("--out", required=True)
    p = sub.add_parser("analyze"); p.add_argument("--index", required=True); p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=3); p.add_argument("--limit", type=int, default=0)
    p.add_argument("--sample", type=int, default=0)
    p = sub.add_parser("probe_all"); p.add_argument("--index", required=True); p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=6)
    p = sub.add_parser("report"); p.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd == "inventory":
        inventory(args.roots, Path(args.out).expanduser())
    elif args.cmd == "analyze":
        analyze(Path(args.index).expanduser(), Path(args.out).expanduser(), args.workers, args.limit, args.sample)
    elif args.cmd == "probe_all":
        probe_all(Path(args.index).expanduser(), Path(args.out).expanduser(), args.workers)
    else:
        report(Path(args.out).expanduser())
