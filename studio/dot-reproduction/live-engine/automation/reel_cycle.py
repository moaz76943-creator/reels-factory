#!/usr/bin/env python3
"""No-network CPU studio job queue. No publishing; no arbitrary shell commands."""
from __future__ import annotations
import argparse, contextlib, fcntl, hashlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

STATES={"WAITING_INPUTS","READY","EXPORTING","REVIEW_READY","REVIEW_FILES_MISSING","REJECTED","STALE_INPUTS"}
FIELDS={"raw","voice","ass","word_times","script","hook_report","preview_report","source_report"}

def sha(p: Path) -> str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()

def read(p: Path):return json.loads(p.read_text())
def atomic(p: Path,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",dir=p.parent,delete=False,encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write("\n");f.flush();os.fsync(f.fileno());t=Path(f.name)
    t.replace(p)

@contextlib.contextmanager
def lock(path: Path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a") as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:yield False;return
        try:yield True
        finally:fcntl.flock(f,fcntl.LOCK_UN)

def safe(root: Path, value: str) -> Path:
    p=(root/value).resolve()
    if not isinstance(value,str) or not p.is_relative_to(root.resolve()):raise ValueError("path outside job")
    return p

def validate_job(root: Path,m: dict) -> dict[str,Path]:
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,80}",m.get("job_id","")):raise ValueError("invalid job ID")
    if not re.fullmatch(r"C\d{3}",m.get("topic_id","")):raise ValueError("invalid topic ID")
    if set(m.get("inputs",{}))!=FIELDS:raise ValueError("required manifest fields differ")
    if not isinstance(m.get("frames"),int) or not 750<=m["frames"]<=1200:raise ValueError("frames outside 25–40 sec")
    paths={}
    for k,v in m["inputs"].items():
        if not isinstance(v,dict) or set(v)!={"path","sha256"}:raise ValueError(f"{k}: expected path and SHA256")
        p=safe(root,v["path"])
        if not p.is_file():raise FileNotFoundError(k)
        if sha(p)!=v["sha256"]:raise ValueError(f"{k}: changed bytes")
        paths[k]=p
    for k in ("hook_report","preview_report"):
        if read(paths[k]).get("pass") is not True:raise ValueError(f"{k}: QA not passed")
    src=read(paths["source_report"])
    if src.get("verified") is not True or not src.get("sources") or src.get("rights_verified") is not True:
        raise ValueError("source and rights evidence not verified")
    return paths

def queue_preflight(registry,queue,repo):
    rows=registry.get("assignments",[]);scripts=queue.get("scripts",[])
    ids=[r["id"] for r in rows];hashes=[r["script_sha256"] for r in rows]
    assert len(ids)==len(set(ids)) and len(hashes)==len(set(hashes)),"central registry duplicates"
    assert queue["repository"]==repo,"wrong queue repository"
    expected={r["id"]:r for r in rows if r["repo"]==repo}
    assert {s["id"] for s in scripts}==set(expected) and len(scripts)==len(expected),"queue incomplete or duplicate"
    assert not (set(expected)&{r["id"] for r in registry.get("hold",[])}),"held topic assigned"
    for s in scripts:
        assert hashlib.sha256(s["voice_script_en"].encode()).hexdigest()==expected[s["id"]]["script_sha256"],"script revision changed"
    return {"pass":True,"repo":repo,"assigned":len(scripts),"state":"PLANNING_ONLY","rendered":0,
            "scope":"ownership and draft integrity; not fact, creative or publication approval"}

def check_review(out:Path,paths:dict[str,Path]):
    p=out/"final-review.json";receipt=out/"verify.stage.json"
    if not p.is_file() or not receipt.is_file():return False
    j=read(p);r=read(receipt)
    if j.get("pass") is not True or r.get("pass") is not True:return False
    mux=out/"mux.stage.json"
    if not mux.is_file():return False
    for rec,keys in ((read(mux),("raw","voice","ass")),(r,("word_times","script"))):
        if rec.get("pass") is not True:return False
        for k in keys:
            f=paths[k];
            if rec.get("input_sha256",{}).get(str(f.resolve()))!=sha(f):return False
    for name in ("master","mobile"):
        f=out/f"{name}.mp4"
        if not f.is_file() or sha(f)!=j.get(name,{}).get("sha256"):return False
    return True

def tick(jobs:Path,engine:Path|None,model:Path|None,registry:dict,repo:str,execute:bool=False):
    with lock(jobs/".cycle.lock") as acquired:
        if not acquired:return {"state":"BUSY_CONTINUE_OLD","started":0,"rendered":0}
        manifests=sorted(jobs.glob("*/job.json"),key=lambda p:(p.stat().st_mtime,p.name,str(p)))
        # Preserve in-progress work over new arrivals; rejected jobs never block successors.
        def priority(p):
            s=p.parent/"state.json"
            return 0 if s.exists() and read(s).get("state")=="EXPORTING" else 1
        for mf in sorted(manifests,key=priority):
            root=mf.parent;state=root/"state.json";s=read(state) if state.exists() else {}
            m=read(mf);fingerprint=sha(mf)
            if s.get("state") in {"REJECTED","STALE_INPUTS","REVIEW_FILES_MISSING"} and s.get("manifest_sha256")==fingerprint:continue
            out=root/"review"
            owner=next((x["repo"] for x in registry["assignments"] if x["id"]==m.get("topic_id")),None)
            if owner!=repo:
                atomic(state,{"state":"REJECTED","manifest_sha256":fingerprint,"error":"wrong topic owner"})
                continue
            try:paths=validate_job(root,m)
            except FileNotFoundError as e:
                atomic(state,{"state":"WAITING_INPUTS","manifest_sha256":fingerprint,"missing":str(e)})
                continue
            except ValueError as e:
                atomic(state,{"state":"STALE_INPUTS","manifest_sha256":fingerprint,"error":str(e)})
                continue
            if check_review(out,paths):
                if s.get("state")=="REVIEW_READY" and s.get("manifest_sha256")==fingerprint:continue
                atomic(state,{"state":"REVIEW_READY","manifest_sha256":fingerprint,"reused":True})
                return {"state":"REVIEW_READY","job":m["job_id"],"reused":True,"started":0}
            if s.get("state")=="REVIEW_READY" and s.get("manifest_sha256")==fingerprint:
                # A sealed technical result may have been archived or removed after
                # creative rejection. Missing outputs are NOT a new production job.
                # Restore the verified artifact or queue an explicit new revision.
                atomic(state,{"state":"REVIEW_FILES_MISSING","manifest_sha256":fingerprint,
                              "error":"previously review-ready outputs absent or changed; do not re-export automatically"})
                continue
            if not execute:return {"state":"READY","job":m["job_id"],"started":0,"rendered":0}
            if not engine or not model or not (engine/"engine/review_export.py").is_file() or not model.is_dir():
                return {"state":"WAITING_RUNTIME","job":m["job_id"],"started":0}
            # The fixed engine entry point caches raw/mux/mobile/verify by SHA and recipe.
            atomic(state,{"state":"EXPORTING","manifest_sha256":fingerprint,"started_at":time.time()})
            cmd=[sys.executable,str(engine/"engine/review_export.py"),"--raw",str(paths["raw"]),
                 "--voice",str(paths["voice"]),"--ass",str(paths["ass"]),
                 "--frames",str(m["frames"]),"--word-times",str(paths["word_times"]),
                 "--script",str(paths["script"]),"--model",str(model),"--out",str(out)]
            env={**os.environ,"PYTHONPATH":str(engine)+os.pathsep+os.environ.get("PYTHONPATH","")}
            try:
                with (root/"cycle.log").open("ab") as log:
                    subprocess.run(cmd,cwd=engine,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
                if not check_review(out,paths):raise ValueError("post-export receipt missing or mismatch")
                atomic(state,{"state":"REVIEW_READY","manifest_sha256":fingerprint,"finished_at":time.time()})
                return {"state":"REVIEW_READY","job":m["job_id"],"started":1,"published":False}
            except (subprocess.CalledProcessError,ValueError) as e:
                atomic(state,{"state":"REJECTED","manifest_sha256":fingerprint,"error":str(e),"log":"cycle.log"})
                # Reject this job only; next tick or another caller can take the next valid job.
                return {"state":"REJECTED","job":m["job_id"],"started":1,"published":False}
        return {"state":"NO_READY_JOB","started":0,"published":False}

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("preflight");a.add_argument("--registry",type=Path,required=True);a.add_argument("--queue",type=Path,required=True);a.add_argument("--repo",required=True)
    b=sub.add_parser("tick");b.add_argument("--jobs",type=Path,required=True);b.add_argument("--registry",type=Path,required=True);b.add_argument("--repo",required=True);b.add_argument("--engine",type=Path);b.add_argument("--model",type=Path);b.add_argument("--execute",action="store_true")
    a=p.parse_args()
    if a.cmd=="preflight":r=queue_preflight(read(a.registry),read(a.queue),a.repo)
    else:r=tick(a.jobs.resolve(),a.engine.resolve() if a.engine else None,a.model.resolve() if a.model else None,read(a.registry),a.repo,a.execute)
    print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":main()
