"""Rank nonadjacent shot pairs for creative inspection.

This is a pixel-similarity cue, not semantic understanding or a release gate.
Use actual director cut times, not the estimated storyboard, and inspect the
highlighted frames. Reuse shared_decode's motion bytes when available.
"""
import argparse
import json
import subprocess
from itertools import combinations
from pathlib import Path

import numpy as np
from qa.ssim_guard import ssim

WIDTH, HEIGHT, FPS = 54, 96, 10
FRACTIONS = (.35, .65, .85)


def rank(raw, cuts, limit=5):
    frames = np.frombuffer(raw, np.uint8).reshape(-1, HEIGHT, WIDTH)
    if len(cuts) < 4 or cuts[0] != 0 or any(b <= a for a, b in zip(cuts, cuts[1:])):
        raise ValueError("Provide strictly rising actual cut times beginning at zero")
    if not len(frames) or abs(cuts[-1] - len(frames) / FPS) > .2:
        raise ValueError("Actual cut duration and sampled stream duration differ")
    if any(b - a < .3 for a, b in zip(cuts, cuts[1:])):
        raise ValueError("Each shot must cover at least three samples")
    indices = [
        [min(len(frames) - 1, int(round((a + (b - a) * q) * FPS)))
         for q in FRACTIONS]
        for a, b in zip(cuts, cuts[1:])
    ]
    out = []
    for i, j in combinations(range(len(indices)), 2):
        if j - i < 2:
            continue
        scores = [(ssim(frames[a], frames[b]), a, b)
                  for a in indices[i] for b in indices[j]]
        best, a, b = max(scores)
        out.append({"shot_pair": [i + 1, j + 1],
                    "sample_times_s": [a / FPS, b / FPS],
                    "max_ssim": round(best, 4),
                    "median_ssim": round(float(np.median([v[0] for v in scores])), 4)})
    out.sort(key=lambda x: (x["max_ssim"], x["median_ssim"]), reverse=True)
    return {"ranked_pairs": out[:limit], "pairs_compared": len(out),
            "scope": "Advisory only: prioritize manual review of similar compositions. "
                     "Camera/crops, lighting, and unrelated symmetric objects can mislead."}


def inspect(video, cuts, limit=5):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(video),
        "-an", "-vf", "fps=10,scale=54:96,format=gray", "-f", "rawvideo", "-"])
    return rank(raw, cuts, limit)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--cuts", required=True, help="Actual director cuts as JSON array")
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    result = inspect(a.video, json.loads(a.cuts))
    a.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
