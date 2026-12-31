#!/usr/bin/env python3
"""Motion-quality guard for rendered Reels (ours, MIT, stdlib+ffmpeg).

Capability 4 (scene meaning changes ~every 2.5s) has a failure mode the
pulse/beat guards miss: motion that is present but broken -- strobe
flicker (rapid luminance reversals, viewer-hostile and a photosafety
risk) and render stutter (freeze-burst cycles from dropped/duplicated
frames). This samples 10 fps grayscale frames and flags:
  * >3 luminance flashes/sec (|mean delta| >= 15, sign-reversing)
  * >=4 freeze-burst cycles (diff < 1.0 for >=0.3s then diff >= 20)
Limits: global luminance only -- a small flashing element can hide;
thresholds are production rules, not a medical photosafety verdict;
human viewing stays final. No music ever in production using this.

Usage: python3 motion_guard.py reel.mp4
Exit 1 when a defect is found.
"""
import argparse, json, subprocess, sys

W, H, FPS = 54, 96, 10


def sample(path):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
        capture_output=True)
    r.check_returncode()
    return sample_from_bytes(r.stdout)

def sample_from_bytes(raw):
    size = W * H
    frames = [raw[i:i + size]
              for i in range(0, len(raw) - size + 1, size)]
    means = [sum(f) / size for f in frames]
    diffs = [sum(abs(x - y) for x, y in zip(a, b)) / size
             for a, b in zip(frames, frames[1:])]
    return means, diffs


def analyze(means, diffs, fps=FPS):
    defects = []
    duration = round(len(means) / fps, 2)
    # strobe: sign-reversing large luminance steps
    steps = [b - a for a, b in zip(means, means[1:])]
    flashes = []
    prev_sign = 0
    for i, s in enumerate(steps):
        if abs(s) < 15:
            continue
        sign = 1 if s > 0 else -1
        if prev_sign and sign != prev_sign:
            flashes.append(i / fps)
        prev_sign = sign
    worst = 0
    for t in flashes:
        worst = max(worst, sum(1 for u in flashes if t <= u < t + 1.0))
    if worst > 3:
        defects.append(f"strobe flicker: {worst} luminance flashes in 1s "
                       f"(max allowed 3)")
    # stutter: freeze >=0.3s then burst
    freeze = max(1, round(0.3 * fps))
    cycles, run = 0, 0
    cycle_windows = []
    for i, d in enumerate(diffs):
        if d < 1.0:
            run += 1
        else:
            if run >= freeze and d >= 20:
                cycles += 1
                cycle_windows.append({"quiet_start_s":round((i-run)/fps,3),"burst_s":round(i/fps,3),"burst_diff":round(d,3)})
            run = 0
    if cycles >= 4:
        defects.append(f"render stutter: {cycles} freeze-burst cycles "
                       f"(max allowed 3)")
    return {"duration_s": duration, "flashes_total": len(flashes),
            "worst_flashes_per_s": worst, "stutter_cycles": cycles, "stutter_windows": cycle_windows,
            "defects": defects, "pass": not defects}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    a = ap.parse_args()
    means, diffs = sample(a.video)
    if len(means) < FPS:
        print(json.dumps({"pass": False,
                          "defects": ["too few frames decoded"]}))
        return 1
    out = analyze(means, diffs)
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
