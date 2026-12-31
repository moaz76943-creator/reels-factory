#!/usr/bin/env python3
"""Rendered-file shot-list gate (2026-12-25 editing cycle).

Verifies the FINAL mp4, not the plan: actual hard cuts (ffmpeg scdet thr=5,
exact on planted + honey-golden-v2) vs planned cut times, shot durations
(GOLDEN 1.8-2.5s band, configurable), and 1-frame flash frames (luma spike
that returns next frame) which scdet alone reports as a cut.
Gradual/dissolve detection deliberately excluded: measured MAD of a planted
dissolve (~1.1) sits below real 2.5D in-shot motion (1.7-6.7), and the
modcluster scenecut gradual class fires halos around every hard cut.
Usage: shot_list_guard.py final.mp4 [--plan cuts.json] [--min-shot 1.8] [--max-shot 2.5]
Exit 1 on any defect (fail-closed)."""
import argparse, json, subprocess, sys
import numpy as np

def scdet_cuts(path, thr=5):
    p = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf", f"scdet=threshold={thr}",
                        "-f", "null", "-"], capture_output=True, text=True)
    return [round(float(l.rsplit(":", 1)[1]), 3) for l in p.stderr.splitlines()
            if "lavfi.scd.time" in l]

def luma_series(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        "scale=54:96:flags=area,format=gray", "-f", "rawvideo", "pipe:1"],
                       capture_output=True, check=True)
    fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, 96, 54)
    return fr.mean(axis=(1, 2))

def duration(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(p.stdout.strip())

def check(path, plan=None, min_shot=1.8, max_shot=2.5, tol=0.15):
    defects, notes = [], []
    cuts = scdet_cuts(path)
    lum = luma_series(path)
    fps = len(lum) / duration(path)
    flashes = []
    for t in range(1, len(lum) - 1):
        if abs(lum[t] - lum[t-1]) > 40 and abs(lum[t+1] - lum[t-1]) < 10:
            flashes.append(round(t / fps, 3))
    for f in flashes:
        defects.append(f"flash_frame@{f}s")
        cuts = [c for c in cuts if abs(c - f) > tol]  # flash is not a cut
    bounds = [0.0] + cuts + [round(duration(path), 3)]
    shots = [round(bounds[i+1] - bounds[i], 3) for i in range(len(bounds) - 1)]
    for i, s in enumerate(shots):
        if s > max_shot:
            defects.append(f"shot{i+1}_too_long:{s}s>{max_shot}s")
        elif s < min_shot and i not in (0, len(shots) - 1):
            defects.append(f"shot{i+1}_too_short:{s}s<{min_shot}s")
    if plan is not None:
        for pc in plan:
            if not any(abs(c - pc) <= tol for c in cuts):
                defects.append(f"missing_cut@{pc}s")
        for c in cuts:
            if not any(abs(c - pc) <= tol for pc in plan):
                defects.append(f"extra_cut@{c}s")
    return {"file": path, "cuts": cuts, "shots_s": shots, "flashes": flashes,
            "defects": defects, "pass": not defects}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file"); ap.add_argument("--plan")
    ap.add_argument("--min-shot", type=float, default=1.8)
    ap.add_argument("--max-shot", type=float, default=2.5)
    a = ap.parse_args()
    plan = json.load(open(a.plan)) if a.plan else None
    r = check(a.file, plan, a.min_shot, a.max_shot)
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if r["pass"] else 1)
