#!/usr/bin/env python3
"""Provider-neutral matched-image preflight. No image modification, no network."""
from __future__ import annotations
import argparse,hashlib,json,re,subprocess
from pathlib import Path
PROVIDERS={"META_IMAGINE","DOT_NATIVE","OTHER_DOCUMENTED"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(root,value):
    p=(root/value).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError("asset outside project or missing")
    return p
def dimensions(p):
    a=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0",str(p)],text=True).strip()
    return tuple(map(int,a.split(",")))
def ssim_region(a,b,r):
    x,y,w,h=[int(r[k]) for k in ("x","y","w","h")]
    filt=f"[0:v]crop={w}:{h}:{x}:{y},format=yuv420p[a];[1:v]crop={w}:{h}:{x}:{y},format=yuv420p[b];[a][b]ssim"
    p=subprocess.run(["ffmpeg","-hide_banner","-i",str(a),"-i",str(b),"-filter_complex",filt,"-frames:v","1","-f","null","-"],capture_output=True,text=True,check=True)
    m=re.findall(r"All:([\d.]+)",p.stderr)
    if not m:raise ValueError("SSIM not measured")
    return float(m[-1])
def check(root,m):
    if m.get("provider") not in PROVIDERS:raise ValueError("unknown provider route")
    if not m.get("topic_id") or not m.get("pair_id") or not m.get("prompt_intent"):raise ValueError("missing topic/pair/prompt intent")
    if m.get("asset_review")!="PASS":raise ValueError("asset visual review must really pass")
    if not m.get("provenance"):raise ValueError("record asset provenance")
    a,b=(safe(root,m[k]["path"])for k in ("before","after"))
    if sha(a)!=m["before"]["sha256"] or sha(b)!=m["after"]["sha256"]:raise ValueError("asset bytes changed")
    da,db=dimensions(a),dimensions(b)
    if da!=db:raise ValueError("camera pair dimensions mismatch")
    if da[0]<720 or da[1]<960:raise ValueError("insufficient resolution")
    anchors=m.get("static_anchors",[])
    if len(anchors)<2:raise ValueError("choose two unchanged image regions, not moving object")
    # Spatially distinct, substantial anchor regions, not arbitrary tiny crops.
    seen=set();scores=[]
    for r in anchors:
        x,y,w,h=(int(r[k])for k in ("x","y","w","h"))
        if min(x,y)<0 or min(w,h)<64 or x+w>da[0] or y+h>da[1] or any(z%2 for z in (x,y,w,h)):raise ValueError("invalid even-pixel anchor geometry")
        key=(x,y,w,h)
        if key in seen:raise ValueError("duplicate anchor")
        seen.add(key)
        scores.append({"anchor":r,"ssim":ssim_region(a,b,r)})
    # Do not accept two copies of the same registered region.
    if len(scores)<2:raise ValueError("insufficient anchors")
    if any(x["ssim"]<.92 for x in scores):return {"pass":False,"error":"static background/camera changed; revise reference edit or use another shot", "anchors":scores}
    return {"pass":True,"provider":m["provider"],"dimensions":da,"anchors":scores,"before_sha256":sha(a),"after_sha256":sha(b),"scope":"static matched-region similarity only. Actual object identity, physical motion, quality and content require visual review."}
def compare(a,b):
    for k in ("topic_id","script_sha256","frames","renderer_version"):
        if a.get(k)!=b.get(k) or a.get(k) is None:raise ValueError("compare same topic, script, frames and engine")
    candidates=[]
    for x in (a,b):
        if x.get("provider") not in PROVIDERS or not x.get("video_sha256") or not x.get("asset_manifest_sha256"):raise ValueError("actual outputs required")
        if x.get("hook_pass") and x.get("mechanical_pass") and x.get("visual_review")=="PASS" and x.get("score_100",0)>=85 and x.get("generation_seconds",0)>0 and x.get("render_seconds",0)>0:
            candidates.append(x)
    if not candidates:return {"state":"NO_PASS","winner":None,"publish":False}
    if len(candidates)==1:return {"state":"ONE_PASSES","winner":candidates[0]["provider"],"publish":False}
    a,b=candidates
    if abs(a["score_100"]-b["score_100"])>=3:
        w=max(candidates,key=lambda x:x["score_100"])
        reason="quality advantage"
    else:
        w=min(candidates,key=lambda x:x["generation_seconds"]+x["render_seconds"]);reason="similar quality, less elapsed time"
    return {"state":"WINNER","winner":w["provider"],"reason":reason,"publish":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    q=sub.add_parser("pair");q.add_argument("--root",type=Path,required=True);q.add_argument("--manifest",type=Path,required=True);q.add_argument("--out",type=Path)
    c=sub.add_parser("compare");c.add_argument("--a",type=Path,required=True);c.add_argument("--b",type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="pair":
        r=check(a.root.resolve(),json.loads(a.manifest.read_text()))
        if a.out:a.out.write_text(json.dumps(r,indent=2))
    else:r=compare(json.loads(a.a.read_text()),json.loads(a.b.read_text()))
    print(json.dumps(r,indent=2));raise SystemExit(r.get("pass") is False)
