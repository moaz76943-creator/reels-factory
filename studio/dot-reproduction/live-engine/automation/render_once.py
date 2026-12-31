#!/usr/bin/env python3
"""Pinned local renderer with input-hash receipts. Never runs or publishes unapproved jobs."""
from __future__ import annotations
import argparse,json,os,subprocess,sys,time
from pathlib import Path
from reel_cycle import atomic,lock,read,sha,safe
from strict_motion_gate import check as strict_motion

def fingerprint(root:Path,html:Path,assets:Path,frames:int):
    f={"html":sha(html),"frames":frames,"fps":30}
    rows=read(assets)
    if not isinstance(rows,list) or not rows:raise ValueError("asset manifest must list actual files")
    names=set()
    for row in rows:
        n=row["path"];p=safe(root,n)
        if n in names or not p.is_file() or sha(p)!=row["sha256"]:raise ValueError("duplicate or changed asset")
        names.add(n)
    f["assets_manifest"]=sha(assets)
    return f

def verify_cached(receipt,output,f):
    if not receipt.is_file() or not output.is_file():return False
    r=read(receipt)
    return r.get("pass") is True and r.get("input")==f and r.get("output_sha256")==sha(output)

def run(root,html,assets,job,frames,stage,creative_reviewed):
    root=root.resolve();html=html.resolve();assets=assets.resolve();job=job.resolve()
    if not html.is_relative_to(root) or not assets.is_relative_to(root):raise ValueError("source outside studio")
    f=fingerprint(root,html,assets,frames);job.mkdir(parents=True,exist_ok=True)
    out=job/f"{stage}.mp4";rec=job/f"{stage}.receipt.json";report=job/f"{stage}.qa.json"
    with lock(job/".render.lock") as got:
        if not got:return {"state":"BUSY_CONTINUE_OLD","rendered":0}
        if verify_cached(rec,out,f) and report.is_file() and strict_motion(read(report))["pass"]:
            return {"state":"REUSED","rendered":0,"receipt":str(rec)}
        if stage=="full":
            preview=job/"preview.mp4";pr=job/"preview.receipt.json"
            preview_qa=job/"preview.qa.json"
            if not creative_reviewed or not verify_cached(pr,preview,f) or not preview_qa.is_file() or not strict_motion(read(preview_qa))["pass"]:
                raise ValueError("full requires passing same-input preview and actual creative review")
        runtime=root/"tools/renderer-runtime/run.sh";cli=root/"tools/givemotion/package/src/cli.js"
        if not runtime.is_file() or not cli.is_file():raise ValueError("pinned renderer runtime missing")
        partial=job/f"{stage}.partial.mp4"
        # No arbitrary shell, only fixed renderer arguments. No publishing.
        cmd=[str(runtime),"node",str(cli),"render",str(html),"-o",str(partial),"--fps","30",
             "--scale","0.5" if stage=="preview" else "1","--quality","high","--workers","2",
             "--capture","beginframe","--muted","--no-cache"]
        start=time.monotonic()
        with (job/f"{stage}.log").open("wb") as log:
            subprocess.run(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True)
        n=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames",
                                   "-show_entries","stream=nb_read_frames","-of","csv=p=0",str(partial)],text=True).strip()
        if int(n)!=frames:raise ValueError("unexpected rendered frames")
        subprocess.run([sys.executable,str(root/"qa/preview_gate.py"),str(partial),"--report",str(report)],
                       cwd=root,check=True,env={**os.environ,"PYTHONPATH":str(root)+os.pathsep+os.environ.get("PYTHONPATH","")})
        strict=strict_motion(read(report));atomic(job/f"{stage}.strict-motion.json",strict)
        if not strict["pass"]:raise ValueError("strict motion QA failed: "+", ".join(strict["errors"]))
        partial.replace(out)
        result={"pass":True,"stage":stage,"input":f,"output_sha256":sha(out),"seconds":round(time.monotonic()-start,3),
                "scope":"mechanical render; no publishing or creative approval"}
        atomic(rec,result);return {"state":"RENDERED","rendered":1,**result}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("studio","html","assets","job"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--frames",type=int,required=True);p.add_argument("--stage",choices=["preview","full"],required=True);p.add_argument("--creative-reviewed",action="store_true")
    a=p.parse_args();print(json.dumps(run(a.studio,a.html,a.assets,a.job,a.frames,a.stage,a.creative_reviewed)))
