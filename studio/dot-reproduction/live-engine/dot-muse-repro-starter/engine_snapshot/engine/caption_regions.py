"""Apply evidence-driven shot-specific safe caption centers without changing clocks.

Only vertical position changes; validate actual 94px rendered pixel bbox after
this operation. A complete highlighted phrase must never move mid-phrase.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

POS = re.compile(r"\\pos\(540,1450\)")
TAGS = re.compile(r"\{[^{}]*\}")
SAFE_CENTER = (1360, 1530)

def seconds(clock):
    h,m,s = clock.split(":")
    return 3600*int(h)+60*int(m)+float(s)

def apply_regions(ass, regions):
    sorted_regions = sorted(regions, key=lambda x: x["start_s"])
    end=-1.0
    counts=[0]*len(sorted_regions)
    for r in sorted_regions:
        a,b,y=r["start_s"],r["end_s"],r["center_y"]
        if not (0 <= a < b and a>=end and type(y) is int and SAFE_CENTER[0]<=y<=SAFE_CENTER[1] and r.get("reason")):
            raise ValueError("invalid/overlapping region, unsafe center, or missing shot evidence")
        end=b
    rows=[];prior=None
    for row in ass.splitlines():
        if row.startswith("Dialogue:"):
            fields=row.split(",",9)
            if len(fields)!=10 or len(POS.findall(fields[-1]))!=1:
                raise ValueError("expected unmodified factory caption position")
            a,b=seconds(fields[1]),seconds(fields[2]);mid=(a+b)/2
            y=1450
            for i,r in enumerate(sorted_regions):
                if r["start_s"]<=mid<r["end_s"]:
                    y=r["center_y"];counts[i]+=1
                    break
            phrase=TAGS.sub("",fields[-1])
            if prior and prior[0]==phrase and a-prior[1]<=.45 and y!=prior[2]:
                raise ValueError("region boundary would move a highlighted phrase mid-line")
            prior=(phrase,b,y)
            if y!=1450:
                fields[-1]=POS.sub(lambda _:f"\\pos(540,{y})",fields[-1])
                row=",".join(fields)
        rows.append(row)
    if any(not n for n in counts):raise ValueError("empty override region")
    return "\n".join(rows)+"\n",{"events_per_region":counts,"regions":sorted_regions,"scope":"positions only; actual pixel bbox and frame review required"}

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--ass",required=True);parser.add_argument("--regions",required=True);parser.add_argument("--out",required=True);parser.add_argument("--report",required=True);a=parser.parse_args()
    out,report=apply_regions(Path(a.ass).read_text(),json.loads(Path(a.regions).read_text()))
    for target,content in [(a.out,out),(a.report,json.dumps(report,indent=2)+"\n")]:
        with Path(target).open("x") as f:f.write(content)
