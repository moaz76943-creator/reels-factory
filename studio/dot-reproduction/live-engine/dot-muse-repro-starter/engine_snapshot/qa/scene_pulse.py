#!/usr/bin/env python3
"""Rendered-video scene-pulse checker (ours, MIT, stdlib+ffmpeg only).

Capability 4 of a million-view Reel: the scene's meaning must change
about every 2.5s -- not background motion, not a slideshow. The beat
plan checks the plan before production; this checks the rendered file
after production. It samples 2 fps grayscale frames and measures
consecutive-frame change (mean absolute difference). A "pulse" is a
sample whose change clears the threshold; the longest stretch without
a pulse is the dead zone a viewer exits in. Pixel change is not
meaning: a busy background can pulse while nothing is understood, and
a slow zoom pulses weakly. Human/peer judgment and the retention
exit analyzer stay the final gates.

Usage: python3 scene_pulse.py reel.mp4 [--max-gap 4.0] [--threshold 6]
Exit 1 when a defect is found.
"""
import argparse, json, subprocess, sys

W, H, FPS = 54, 96, 2

def sample_diffs(path):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
        capture_output=True)
    r.check_returncode()
    return diffs_from_bytes(r.stdout)

def diffs_from_bytes(raw):
    size = W * H
    frames = [raw[i:i + size]
              for i in range(0, len(raw) - size + 1, size)]
    diffs = []
    for a, b in zip(frames, frames[1:]):
        diffs.append(sum(abs(x - y) for x, y in zip(a, b)) / size)
    return diffs

def analyze(diffs, threshold=6.0, max_gap=4.0):
    step = 1.0 / FPS
    pulses = [round((i + 1) * step, 2) for i, d in enumerate(diffs)
              if d >= threshold]
    duration = round((len(diffs) + 1) * step, 2)
    marks = [0.0] + pulses + [duration]
    gaps = [(round(b - a, 2), a, b) for a, b in zip(marks, marks[1:])]
    longest = max(gaps) if gaps else (0.0, 0.0, 0.0)
    defects = []
    if duration < 5:
        defects.append(f"too short to judge pulse: {duration}s")
    if longest[0] > max_gap:
        defects.append(
            f"dead zone {longest[0]}s without scene change "
            f"({longest[1]}s->{longest[2]}s), max allowed {max_gap}s")
    if duration >= 20 and len(pulses) < duration / 5:
        defects.append(
            f"slideshow risk: only {len(pulses)} pulses in {duration}s")
    return {"duration_s": duration, "pulses": len(pulses),
            "pulse_times_s": pulses,
            "longest_gap_s": longest[0],
            "longest_gap_window_s": [longest[1], longest[2]],
            "mean_diff": round(sum(diffs) / len(diffs), 2) if diffs else 0,
            "defects": defects, "pass": not defects}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--threshold", type=float, default=6.0)
    ap.add_argument("--max-gap", type=float, default=4.0)
    a = ap.parse_args()
    diffs = sample_diffs(a.video)
    if not diffs:
        print(json.dumps({"pass": False,
                          "defects": ["no frames decoded"]}))
        return 1
    out = analyze(diffs, a.threshold, a.max_gap)
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["pass"] else 1

if __name__ == "__main__":
    sys.exit(main())
