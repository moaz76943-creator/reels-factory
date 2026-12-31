"""Conservative low-resolution preflight for borderline quiet-to-cut motion.
Independent advisory only: exact native motion QA and visual review remain mandatory.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from qa.motion_guard import sample

def inspect(diffs, fps=10, quiet_threshold=1.15, burst_threshold=20.0):
    if fps != 10 or not 1.0 <= quiet_threshold <= 1.15 or burst_threshold != 20.0:
        raise ValueError('Unverified advisory parameters')
    if not diffs or any(not math.isfinite(x) or x<0 for x in diffs):
        raise ValueError('Invalid sampled motion')
    run=0
    hits=[]
    for i, delta in enumerate(diffs):
        if delta < quiet_threshold:
            run+=1
        else:
            if run>=3 and delta>=burst_threshold:
                hits.append({'quiet_start_s':round((i-run)/fps,3),'burst_s':round(i/fps,3),'burst_diff':round(delta,3),'native_probe_window_s':[round(max(0,(i-run)/fps-.2),3),round((i+3)/fps,3)]})
            run=0
    return {'status':'REVIEW_BOUNDARY_BEFORE_FULL' if hits else 'NO_BORDERLINE_WARNING','warnings':hits,'quiet_threshold':quiet_threshold,'burst_threshold':burst_threshold,'fps':fps,'scope':'Preview advisory only; no native pass, encoder-frame, audience or publication inference.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('preview',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args()
    m,d=sample(str(a.preview))
    if len(m)<10:raise ValueError('Too few decoded frames')
    report=inspect(d)
    a.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    return 2 if report['warnings'] else 0
if __name__=='__main__':raise SystemExit(main())
