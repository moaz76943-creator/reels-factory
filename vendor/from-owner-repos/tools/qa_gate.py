#!/usr/bin/env python3
"""Anti-slop QA gate. Usage: qa_gate.py video.mp4 [--script script.txt]"""
import math
import re
import argparse, json, subprocess, sys
from pathlib import Path
from fractions import Fraction
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from yasmin_reels.audio_master import measure_lufs, silence_gaps
from yasmin_reels.config import check_text

def probe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json",
                        "-show_streams", "-show_format", str(path)],
                       check=True, capture_output=True, text=True)
    return json.loads(r.stdout)

def freeze_starts(video: Path) -> list[float]:
    """Decode the entire video. Timestamps flag near-identical frames for review."""
    run = subprocess.run(
        ["ffmpeg", "-nostdin", "-nostats", "-xerror", "-i", str(video),
         "-map", "0:v:0", "-an", "-vf", "freezedetect=n=-60dB:d=0.5", "-f", "null", "-"],
        check=True, capture_output=True, text=True)
    return [float(t) for t in re.findall(r"freeze_start:\s+([-0-9.eE+]+)", run.stderr)]


def contact_sheet(video: Path, out: Path, duration=None) -> Path:
    duration = float(duration or probe(video)["format"]["duration"])
    if duration <= 0:
        raise ValueError("Missing video duration")
    # One sample per equal interval, covering the full reel in reading order.
    grid = f"fps=15/{duration:.9f}:round=near,scale=216:384,tile=5x3"

    subprocess.run(["ffmpeg", "-y", "-i", str(video), "-vf",
                    grid, "-frames:v", "1", str(out)],
                   check=True, capture_output=True)
    return out

def stream_timing(video, audio):
    """Compare track boundaries, not the duration of the whole container."""
    if not video or not audio:
        return None
    try:
        vs, astart = float(video["start_time"]), float(audio["start_time"])
        vd, ad = float(video["duration"]), float(audio["duration"])
    except (KeyError, ValueError, TypeError):
        return None
    if not all(map(math.isfinite, (vs, astart, vd, ad))) or min(vd, ad) <= 0:
        return None
    return dict(start_s=astart-vs, end_s=(astart+ad)-(vs+vd), duration_s=ad-vd)


def check(video: Path, script: Path | None = None) -> dict:
    info = probe(video)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(v.get("duration") if v.get("duration") not in (None, "N/A") else info["format"]["duration"])
    try:
        fps = float(Fraction(v.get("avg_frame_rate", "0")))
    except (ValueError, ZeroDivisionError, TypeError):
        fps = 0.0
    lufs = measure_lufs(video) if a else None
    gaps = silence_gaps(video) if a else []
    freezes = freeze_starts(video) if fps > 0 else None
    timing = stream_timing(v, a)
    checks = {
        "no_freeze_half_second": freezes == [],
        "resolution_1080x1920": (v["width"], v["height"]) == (1080, 1920),
        "fps_30_or_60": fps in (30.0, 60.0),
        "audio_present": a is not None,
        "lufs_-16_-12": lufs is not None and -16 <= lufs <= -12,
        "av_duration_match": timing is not None and abs(timing["duration_s"]) <= .25,
        "av_boundaries": timing is not None and abs(timing["start_s"]) <= .12
                         and abs(timing["end_s"]) <= .25,
        "silence_gap_le_0.7": all(g <= 0.7 for g in gaps),
        "no_banned_words": not check_text(script.read_text(encoding="utf-8")) if script else True,
    }
    sheet = contact_sheet(video, video.with_name("contact_sheet.png"), dur)
    return {"pass": all(checks.values()), "scope": "technical_only",
            "publish_approved": False, "music_detection": "UNKNOWN",
            "narration_verified": False, "script_checked": script is not None, "checks": checks, "duration": dur,
            "fps": fps, "lufs": round(lufs, 2) if lufs is not None else None, "silence_gaps": gaps,
            "audio_minus_video": timing, "freeze_starts_s": freezes, "contact_sheet": str(sheet)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video")
    ap.add_argument("--script"); args = ap.parse_args()
    result = check(Path(args.video), Path(args.script) if args.script else None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["pass"] else 1)
