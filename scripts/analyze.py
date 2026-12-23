#!/usr/bin/env python3
"""Rank reels by hook type. CSV columns: title,hook_type,views,avg_watch_pct,shares,saves"""
import csv
import sys
import collections

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
agg = collections.defaultdict(lambda: [0, 0.0, 0])
for r in rows:
    a = agg[r["hook_type"]]
    a[0] += 1
    a[1] += float(r["avg_watch_pct"])
    a[2] += int(r["shares"]) + int(r["saves"])

print(f"{'hook':<20}{'n':>3}{'avg_watch%':>12}{'shares+saves':>14}")
for k, (n, w, s) in sorted(agg.items(), key=lambda x: -x[1][1] / x[1][0]):
    print(f"{k:<20}{n:>3}{w / n:>12.1f}{s:>14}")
