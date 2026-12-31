"""Data-only admission contract; never execute caller-supplied commands or code."""
import argparse
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

REPO_RE=re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
ID_RE=re.compile(r"^[A-Za-z0-9_-]{6,100}$")
SHA_RE=re.compile(r"^[a-f0-9]{64}$")
FIELDS={"schema_version","status","request_id","repo","topic_id","english_script","arabic_translation","source_urls","hook_options","assets","voice","music","target_duration_sec","output_claim"}
def check(request,registry):
    errors=[]
    if not isinstance(request,dict) or set(request)!=FIELDS:return ["missing, extra, or executable fields forbidden"]
    if request["schema_version"]!=1 or request["status"]!="REQUEST_READY_NOT_RENDERED" or request["output_claim"] is not False:errors.append("only unrendered requests; no production claim")
    if not ID_RE.fullmatch(str(request["request_id"])) or not REPO_RE.fullmatch(str(request["repo"])):errors.append("invalid request or repo identifier")
    owner=next((r.get("repo") for r in registry.get("assignments",[]) if r.get("id")==request["topic_id"]),None)
    if owner!=request["repo"]:errors.append("topic not allocated to requesting repo")
    for name,minmax in [("english_script",(40,900)),("arabic_translation",(40,1600))]:
        val=request[name]
        if not isinstance(val,str) or not minmax[0]<=len(val)<=minmax[1] or "REPLACE" in val:errors.append("invalid script field: "+name)
    if request["voice"]!="kokoro_am_michael" or request["music"] is not False:errors.append("voice/music violates owner rule")
    if type(request["target_duration_sec"]) not in (int,float) or not 25<=request["target_duration_sec"]<=30:errors.append("duration outside owner preference")
    urls=request["source_urls"]
    if not isinstance(urls,list) or not 1<=len(urls)<=8 or any(not isinstance(u,str) or urlparse(u).scheme!="https" or not urlparse(u).hostname or "REPLACE" in u for u in urls):errors.append("verified source URLs missing")
    hooks=request["hook_options"]
    if not isinstance(hooks,list) or len(hooks)!=3 or any(not isinstance(h,dict) or set(h)!={"spoken","visual_event"} or not isinstance(h["spoken"],str) or not 2<=len(h["spoken"].split())<=12 or not isinstance(h["visual_event"],str) or len(h["visual_event"])<12 for h in hooks):
        errors.append("three real distinct written hook ideas required")
    elif len({h["spoken"].strip().lower() for h in hooks})!=3:errors.append("duplicate hook")
    assets=request["assets"];seen=set()
    if not isinstance(assets,list) or not 1<=len(assets)<=20:errors.append("actual image assets with SHA required")
    else:
        for a in assets:
            if not isinstance(a,dict) or set(a)!={"path","sha256","provider","provenance"}:errors.append("invalid asset record");continue
            p=a["path"]
            if not isinstance(p,str) or PurePosixPath(p).is_absolute() or ".." in PurePosixPath(p).parts or not p.startswith("studio/dot-reproduction/muse-render-requests/assets/") or PurePosixPath(p).suffix.lower() not in {".png",".webp",".jpg",".jpeg"} or p in seen:
                errors.append("unsafe or duplicate asset path")
            seen.add(p)
            if not SHA_RE.fullmatch(str(a["sha256"])) or a["provider"] not in {"META_IMAGINE","DOT_NATIVE","LICENSED_STOCK","OWN_ORIGINAL"} or not isinstance(a["provenance"],str) or len(a["provenance"])<10:errors.append("asset hash/provider/provenance missing")
    return errors

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--request",type=Path,required=True);p.add_argument("--registry",type=Path,required=True);a=p.parse_args()
    e=check(json.loads(a.request.read_text()),json.loads(a.registry.read_text()))
    print(json.dumps({"pass":not e,"errors":e,"scope":"data admission only, not actual render or publication; Dot must review assets, facts, provenance and SHA"},indent=2));raise SystemExit(bool(e))
