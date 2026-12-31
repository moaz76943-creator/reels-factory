"""Check actual browser-measured DOM traces; not a substitute for pixel review."""
from __future__ import annotations
import argparse,gzip,json,math
from pathlib import Path

def evaluate(rows,expected_frames,title="title",tag="tag",minimum_gap=19,caption_top=1280):
    failures=[];gaps=[];bottoms=[];count=0
    for idx,row in enumerate(rows):
        if row.get("frame")!=idx: failures.append({"frame":idx,"reason":"FRAME_SEQUENCE"});continue
        layers=row.get("actual_dom_layers",{})
        if title not in layers or tag not in layers:failures.append({"frame":idx,"reason":"MISSING_LAYER"});continue
        a,b=layers[title],layers[tag]
        if b.get("visibility")!="visible" or b.get("display")=="none":continue
        try:
            ax,ay,aw,ah=[float(a["rect"][k]) for k in ("x","y","w","h")]
            bx,by,bw,bh=[float(b["rect"][k]) for k in ("x","y","w","h")]
            if not all(math.isfinite(x) for x in (ax,ay,aw,ah,bx,by,bw,bh)) or min(aw,ah,bw,bh)<=0:raise ValueError()
        except (ValueError,KeyError,TypeError):failures.append({"frame":idx,"reason":"INVALID_RECT"});continue
        gap=by-(ay+ah);bottom=by+bh;gaps.append(gap);bottoms.append(bottom);count+=1
        if a.get("visibility")=="visible" and a.get("display")!="none" and gap<minimum_gap:failures.append({"frame":idx,"reason":"TITLE_TAG_OVERLAP","gap_px":round(gap,3)})
        if bottom>=caption_top or bx<0 or bx+bw>1080 or by<0:failures.append({"frame":idx,"reason":"TAG_OUTSIDE_SAFE_AREA","bottom_px":round(bottom,3)})
    if len(rows)!=expected_frames:failures.append({"reason":"FRAME_COUNT","actual":len(rows),"expected":expected_frames})
    if not count:failures.append({"reason":"NO_ACTIVE_TAG_EVIDENCE"})
    return {"pass":not failures,"frames":len(rows),"active_tag_frames":count,"min_gap_px":min(gaps,default=None),"max_tag_bottom":max(bottoms,default=None),"failure_count":len(failures),"failures":failures,"scope":"DOM geometry of actual measured callbacks only; independent final pixel and creative review still required"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--trace",required=True);p.add_argument("--frames",type=int,required=True);p.add_argument("--tag",default="tag");p.add_argument("--title",default="title");p.add_argument("--out",required=True);a=p.parse_args()
    opener=gzip.open if a.trace.endswith(".gz") else open
    with opener(a.trace,"rt") as f:rows=[json.loads(line) for line in f if line.strip()]
    r=evaluate(rows,a.frames,a.title,a.tag)
    Path(a.out).write_text(json.dumps(r,indent=2)+"\n")
    print({k:v for k,v in r.items() if k!="failures"});raise SystemExit(0 if r["pass"] else 78)
if __name__=="__main__":main()
