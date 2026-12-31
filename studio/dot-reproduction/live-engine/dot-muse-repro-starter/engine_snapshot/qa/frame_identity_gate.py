"""Prove render-equivalence after a tool or renderer optimization.
Exact decoded pixels at all frame indexes; not a creative or audio approval."""
import argparse
import json
import subprocess
from pathlib import Path
from engine.segment_repair import spec, decoded_hashes, digest

def compare(before, after):
    before,after=Path(before),Path(after)
    a,an=spec(before);b,bn=spec(after)
    if a!=b or an!=bn:
        return {"pass":False,"reason":"format/frame count mismatch","from_frames":an,"to_frames":bn}
    ah,bh=decoded_hashes(before),decoded_hashes(after)
    mismatches=[i for i,(x,y) in enumerate(zip(ah,bh)) if x!=y]
    passed=len(ah)==len(bh)==an and not mismatches
    return {"pass":passed,"frames":an,"identical_frames":sum(x==y for x,y in zip(ah,bh)),
            "mismatch_frames":mismatches[:100],"decoded_counts":[len(ah),len(bh)],
            "before_sha256":digest(before),"after_sha256":digest(after),"scope":"decoded H264 yuv420p video identity only"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("before");p.add_argument("after");p.add_argument("--report",required=True,type=Path)
    a=p.parse_args()
    try:r=compare(a.before,a.after)
    except (OSError,ValueError,KeyError,IndexError,subprocess.CalledProcessError) as e:r={"pass":False,"reason":str(e)}
    a.report.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r));raise SystemExit(0 if r["pass"] else 1)
