"""Verify a canonical Dot reference render directly against GitHub Actions.

Never execute artifact code. Never treat reference success as Muse adoption or
release approval. The runner's report alone is not evidence: verify official
run and artifact records, the ZIP digest, actual video bytes and frame count.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

REPO="moaz76943-creator/dot"
WORKFLOW=".github/workflows/dot-reference-render.yml"
MAX_ARTIFACT=100*1024*1024
HEX=re.compile(r"^[0-9a-f]{40}$")
SHA=re.compile(r"^[0-9a-f]{64}$")

def digest(b:bytes)->str:
    return hashlib.sha256(b).hexdigest()

def api(endpoint:str)->bytes:
    return subprocess.check_output(["gh","api",endpoint],timeout=120)

def require(flag:bool,message:str):
    if not flag:raise ValueError(message)

def verify_records(run:dict,artifact:dict,expected_head:str,run_id:int)->None:
    require(bool(HEX.fullmatch(expected_head)),"expected trusted workflow/source commit SHA required")
    require(run.get("id")==run_id and run.get("repository",{}).get("full_name")==REPO,"wrong repository or run")
    require(run.get("path")==WORKFLOW and run.get("head_sha")==expected_head,"workflow path or trusted commit mismatch")
    require(run.get("status")=="completed" and run.get("conclusion")=="success","run is not completed successfully")
    require(run.get("event")=="workflow_dispatch","unexpected workflow trigger")
    attempt=run.get("run_attempt")
    require(type(attempt) is int and attempt>0,"missing run attempt")
    require(artifact.get("name")==f"dot-reference-oven-{run_id}-{attempt}" and artifact.get("expired") is False,"wrong or expired artifact")
    require(artifact.get("workflow_run",{}).get("id")==run_id,"artifact not linked to official run")
    require(type(artifact.get("size_in_bytes")) is int and 0<artifact["size_in_bytes"]<=MAX_ARTIFACT,"artifact too large or invalid")
    d=artifact.get("digest","")
    require(isinstance(d,str) and d.startswith("sha256:") and bool(SHA.fullmatch(d.removeprefix("sha256:"))),"official artifact digest missing")

def inspect_zip(data:bytes,run:dict,artifact:dict,expected_head:str)->tuple[dict,bytes]:
    require(len(data)<=MAX_ARTIFACT,"artifact zip too large")
    require(digest(data)==artifact["digest"].removeprefix("sha256:"),"official artifact ZIP digest mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries=z.infolist()
        names=[x.filename for x in entries]
        require(len(entries)<=30 and len(set(names))==len(names),"unexpected/duplicate artifact entries")
        require(sum(x.file_size for x in entries)<=MAX_ARTIFACT,"artifact decompressed size too large")
        require(all(not x.filename.startswith("/") and ".." not in Path(x.filename).parts and not x.flag_bits&1 for x in entries),"unsafe artifact entries")
        require("receipt.json" in names and "oven-reference.mp4" in names,"missing receipt or actual reference video")
        require(z.getinfo("receipt.json").file_size<128*1024,"oversized receipt")
        r=json.loads(z.read("receipt.json"))
        require(r.get("schema_version")==1 and r.get("scope")=="canonical_github_reference_render_only" and r.get("status")=="PASS","reference receipt did not pass")
        require(r.get("repository")==REPO and r.get("source_commit")==expected_head,"receipt source mismatch")
        require(str(r.get("run_id"))==str(run["id"]) and str(r.get("run_attempt"))==str(run["run_attempt"]),"receipt run mismatch")
        require(r.get("reference")=="oven-034" and r.get("publish") is False and r.get("muse_adoption_verified") is False,"invalid reference scope")
        o=r.get("output",{})
        require(o.get("path")=="oven-reference.mp4","unexpected output path")
        b=z.read("oven-reference.mp4")
        require(bool(SHA.fullmatch(str(o.get("sha256","")))) and digest(b)==o["sha256"] and len(b)==o.get("bytes"),"video bytes/receipt mismatch")
        require(o.get("width")==1080 and o.get("height")==1920 and o.get("frame_count")==60,"unexpected reference dimensions/frame count")
        require(str(o.get("fps")) in {"30","30.0","30/1"},"unexpected frame rate")
        return r,b

def ffprobe_video(b:bytes)->dict:
    with tempfile.TemporaryDirectory(prefix="dot-reference-verify-") as temp:
        p=Path(temp)/"reference.mp4";p.write_bytes(b)
        out=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_read_frames","-of","json",str(p)],timeout=60))
    s=out["streams"][0]
    require(s.get("width")==1080 and s.get("height")==1920 and s.get("avg_frame_rate")=="30/1" and int(s["nb_read_frames"])==60,"independently decoded video shape/cadence failed")
    return s

def verify(run_id:int,expected_head:str)->dict:
    run=json.loads(api(f"repos/{REPO}/actions/runs/{run_id}"))
    listing=json.loads(api(f"repos/{REPO}/actions/runs/{run_id}/artifacts?per_page=100"))
    name=f"dot-reference-oven-{run_id}-{run.get('run_attempt')}"
    matches=[a for a in listing.get("artifacts",[]) if a.get("name")==name]
    require(len(matches)==1,"canonical artifact count must be exactly one")
    artifact=matches[0]
    verify_records(run,artifact,expected_head,run_id)
    data=api(f"repos/{REPO}/actions/artifacts/{artifact['id']}/zip")
    r,b=inspect_zip(data,run,artifact,expected_head)
    s=ffprobe_video(b)
    return {"pass":True,"scope":"official canonical GitHub reference proof only; no Muse adoption or publishing",
            "repo":REPO,"run_id":run_id,"run_url":run["html_url"],"head_sha":expected_head,
            "artifact_id":artifact["id"],"artifact_zip_sha256":digest(data),"video_sha256":digest(b),
            "independent_ffprobe":s,"runner_receipt":r}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run-id",type=int,required=True);p.add_argument("--expected-head",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    try:result=verify(a.run_id,a.expected_head)
    except (ValueError,KeyError,TypeError,subprocess.SubprocessError,zipfile.BadZipFile,IndexError) as exc:result={"pass":False,"scope":"reference proof not verified","error":str(exc)[:300]}
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2));raise SystemExit(not result["pass"])
