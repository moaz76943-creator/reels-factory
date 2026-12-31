#!/usr/bin/env python3
"""Shot-edge stillness guard for the rendered file (numpy+ffmpeg, MIT, ours).

A shot that demonstrably moves in its middle but is still in its first
or last 0.4s is an editing defect no other guard sees: the 2.5D move
finished early and the editor held the frame before cutting, or the
move starts late after the cut (dead air for the eye). scene_pulse
(2fps, 4s max gap), freezedetect (>=1.5s) and takecheck (frozen
500ms, advisory, false-fires on real motion) all pass a 0.4-0.6s
edge hold inside an otherwise moving shot.

Method: 10fps 54x96 gray MAD series; cuts = MAD>18 merged >=0.9s
apart (or --plan boundaries). Per shot >=1.2s: defect when mid-shot
MAD >=1.0 (it moves) and an edge 0.4s mean MAD <0.6 and <20% of mid.
Whole-static shots are noted, not defected here (freeze/hook guards
own them). Last shot's last edge exempt (loop-return hold).
Calibration 2026-12-25: honey-golden v1+v2 moving shots edge MAD
>=1.30 first / >=1.81 last, mid >=3.91 moving vs 0.08 whole-static;
planted edge holds measure 0.00, planted mid 1.29-1.64.
Usage: shot_edge_guard.py reel.mp4 [--plan cuts.json]
Exit 1 on defect (fail-closed)."""
import argparse, json, subprocess, sys
import numpy as np

W, H, FPS = 54, 96, 10

def mad_series(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        f"fps={FPS},scale={W}:{H}:flags=area,format=gray",
                        "-f", "rawvideo", "pipe:1"],
                       capture_output=True, check=True)
    fr = np.frombuffer(p.stdout, np.uint8)
    fr = fr[:len(fr) // (W * H) * W * H].reshape(-1, H, W).astype(float)
    return np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2)), len(fr) / FPS

def check(path, plan=None):
    mad, dur = mad_series(path)
    if plan:
        cuts = sorted(float(c) for c in plan)
    else:
        cuts = []
        for i, m in enumerate(mad):
            t = (i + 1) / FPS
            if m > 18 and (not cuts or t - cuts[-1] >= 0.9):
                cuts.append(round(t, 2))
    bounds = [0.0] + cuts + [round(dur, 2)]
    defects, notes, shots = [], [], []
    for si, (a, b) in enumerate(zip(bounds, bounds[1:])):
        seg = [(round((i + 1) / FPS, 2), float(mad[i]))
               for i in range(len(mad)) if a + 0.05 < (i + 1) / FPS < b - 0.05]
        if b - a < 1.2 or not seg:
            shots.append({"t": [a, b], "skipped_short": True}); continue
        first = [m for t, m in seg if t < a + 0.45]
        last = [m for t, m in seg if t > b - 0.45]
        mid = [m for t, m in seg if a + 0.45 <= t <= b - 0.45]
        f = float(np.mean(first)) if first else 0.0
        l = float(np.mean(last)) if last else 0.0
        m = float(np.mean(mid)) if mid else 0.0
        shots.append({"t": [a, b], "mad_first04": round(f, 2),
                      "mad_mid": round(m, 2), "mad_last04": round(l, 2)})
        if m < 1.0:
            notes.append(f"shot{si+1}_{a}-{b}s_static_or_slow_mid_mad{m:.2f}")
            continue
        if f < 0.6 and f < 0.2 * m:
            defects.append(f"shot{si+1}_{a}-{b}s_dead_start:first04_mad{f:.2f}_mid{m:.2f}")
        if si < len(bounds) - 2 and l < 0.6 and l < 0.2 * m:
            defects.append(f"shot{si+1}_{a}-{b}s_dead_end:last04_mad{l:.2f}_mid{m:.2f}")
    return {"file": path, "cuts": cuts, "shots": shots, "notes": notes,
            "defects": defects, "pass": not defects}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("file")
    ap.add_argument("--plan")
    a = ap.parse_args()
    plan = json.load(open(a.plan)) if a.plan else None
    r = check(a.file, plan)
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if r["pass"] else 1)
