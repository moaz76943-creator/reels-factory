#!/usr/bin/env python3
"""Shot-variety guard for the rendered file (numpy+ffmpeg, MIT, ours).

shot_list_guard verifies cuts exist and shot durations fit the band.
It cannot see WHAT changed at a cut: two consecutive shots generated
from the same anchor image (GOLDEN uses 10-12 same-anchor stills) can
be near-identical framing, so the viewer gets a jump/fake cut instead
of a new visual beat; a reused shot later in the Reel likewise passes
every existing guard (takecheck only catches exact segment replay).
This samples each shot's mid-frame (54x96 gray, caption band rows
48-68% excluded), and compares fingerprints with brightness/contrast-
invariant correlation (lesson from carlok/uncut, MIT, documented
2026-12-25: fingerprint excluding captions, compare after removing
brightness/contrast) plus MAD.

Calibration (2026-12-25, honey images + 2 real Reels):
  real consecutive shots: corr <= 0.61, MAD >= 29.2
  identical / brightness+0.08 / zoom 1.05 / caption-only change:
      corr 1.0 / 1.0 / 0.925 / 1.0  (MAD 0 / 17.0 / 13.2 / 0.02)
  zoom 1.15 / pan 3%: corr 0.734 / 0.79 (real reframing, passes)
Defect: consecutive corr >= 0.88 (fake/jump cut); warning >= 0.80.
Defect: non-consecutive corr >= 0.92 (reused shot), first/last pair
exempt (intentional loop return). --plan cuts.json defines shot
boundaries from the plan, catching fake cuts scdet never fires on.
Exit 1 on defect. Human viewing remains final judge of beauty.
"""
import argparse, json, re, subprocess, sys

import numpy as np

FPS, W, H = 5, 54, 96
CAP_TOP, CAP_BOT = 46, 66          # caption band rows excluded
CONSEC_DEFECT, CONSEC_WARN = 0.88, 0.80
REUSE_DEFECT = 0.92


def sample_frames(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
        capture_output=True, check=True).stdout
    n = W * H
    a = np.frombuffer(raw, dtype=np.uint8)
    return a[:len(a) // n * n].reshape(-1, H, W).astype(float)


def scdet_cuts(path):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf",
                        "scdet=threshold=5", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [float(x) for x in re.findall(r"lavfi\.scd\.time: ([\d.]+)",
                                         r.stderr)]


def fingerprint(frame):
    return np.delete(frame, np.s_[CAP_TOP:CAP_BOT], 0)


def compare(a, b):
    mad = float(np.abs(a - b).mean())
    if a.std() < 1e-6 or b.std() < 1e-6:
        corr = 1.0 if mad < 1.0 else 0.0
    else:
        corr = float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
    return mad, corr


def analyze(frames, cuts):
    dur = len(frames) / FPS
    bounds = [0.0] + sorted(c for c in cuts if 0 < c < dur) + [dur]
    shots = []
    for a, b in zip(bounds, bounds[1:]):
        idx = min(len(frames) - 1, int((a + b) / 2 * FPS))
        shots.append((a, b, fingerprint(frames[idx])))
    defects, warnings, pairs = [], [], []
    for i in range(len(shots) - 1):
        mad, corr = compare(shots[i][2], shots[i + 1][2])
        pairs.append({"pair": [i, i + 1], "mad": round(mad, 2),
                      "corr": round(corr, 3)})
        msg = (f"fake/jump cut shot {i}->{i+1} at {shots[i+1][0]:.2f}s "
               f"(corr {corr:.3f}, MAD {mad:.1f}: framing barely changes)")
        if corr >= CONSEC_DEFECT:
            defects.append(msg)
        elif corr >= CONSEC_WARN:
            warnings.append(msg)
    for i in range(len(shots)):
        for j in range(i + 2, len(shots)):
            if i == 0 and j == len(shots) - 1:
                continue  # loop return is intentional
            mad, corr = compare(shots[i][2], shots[j][2])
            if corr >= REUSE_DEFECT:
                defects.append(
                    f"reused shot {i} again at {j} ({shots[j][0]:.2f}s, "
                    f"corr {corr:.3f}, MAD {mad:.1f})")
    return {"shots": len(shots), "pairs": pairs,
            "defects": defects, "warnings": warnings}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--plan", help="JSON list of planned cut times, "
                    "or {\"cuts\": [...]}")
    a = ap.parse_args()
    frames = sample_frames(a.video)
    if a.plan:
        plan = json.load(open(a.plan))
        cuts = plan["cuts"] if isinstance(plan, dict) else plan
        source = "plan"
    else:
        cuts, source = scdet_cuts(a.video), "scdet"
    out = analyze(frames, cuts)
    out.update({"video": a.video, "cut_source": source,
                "pass": not out["defects"]})
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(1 if out["defects"] else 0)


if __name__ == "__main__":
    main()
