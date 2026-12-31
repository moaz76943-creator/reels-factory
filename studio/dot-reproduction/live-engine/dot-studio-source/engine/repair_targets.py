"""Map measured visual defects to actual cached frame ranges, not speculative fixes.

This only proposes rerender candidates. Scene code changes can affect more
frames, so source-dependency checks and whole-output QA remain mandatory.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

def targets(windows,parts,fps,pad_s=.15):
    if not isinstance(fps,(int,float)) or not math.isfinite(fps) or fps<=0:
        raise ValueError("invalid frame rate")
    if not isinstance(pad_s,(int,float)) or not 0<=pad_s<=1:
        raise ValueError("invalid repair margin")
    if not parts:raise ValueError("no actual frame ranges")
    prev=0
    for p in parts:
        a,b=p['a'],p['b']
        if type(a)!=int or type(b)!=int or a!=prev or b<=a:
            raise ValueError("non-contiguous segment frame map")
        prev=b
    duration=prev/fps;selected=set();report=[]
    for window in windows:
        start=float(window['quiet_start_s']);end=float(window['burst_s'])
        if not all(map(math.isfinite,(start,end))) or not 0<=start<=end<duration:
            raise ValueError("defect window outside actual reel")
        lo=max(0,math.floor((start-pad_s)*fps));hi=min(prev,math.ceil((end+pad_s)*fps)+1)
        matches=[i for i,p in enumerate(parts) if p['a']<hi and p['b']>lo]
        selected.update(matches);report.append({'frames':[lo,hi],'parts':matches,'source_window':window})
    count=sum(parts[i]['b']-parts[i]['a'] for i in selected)
    return {'candidate_part_indexes':sorted(selected),'candidate_frames':count,'total_frames':prev,
            'candidate_windows':report,'scope':'candidate ranges only; no speed claim, no automatic reuse without dependency and decoded full-output checks'}
def main():
    p=argparse.ArgumentParser();p.add_argument('motion');p.add_argument('parts');p.add_argument('--fps',type=float,required=True);p.add_argument('--out',required=True);a=p.parse_args()
    m=json.loads(Path(a.motion).read_text());pmap=json.loads(Path(a.parts).read_text())
    r=targets(m['stutter_windows'],pmap['parts'],a.fps);Path(a.out).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
