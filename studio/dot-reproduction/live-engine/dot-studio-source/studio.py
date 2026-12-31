#!/usr/bin/env python3
"""Local orchestration of existing tools. No network, rendering engine, or publishing API here."""
import argparse,hashlib,json,math,os,pathlib,re,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parent
def digest(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p): return json.loads(pathlib.Path(p).read_text())
def run(args,**kw): return subprocess.run([str(v) for v in args],capture_output=True,text=True,**kw)
def repo_file(p):
    p=(ROOT/p).resolve()
    if not p.is_relative_to(ROOT):raise ValueError("outside repository")
    return p
def check_plan(j,check_files=True):
    errors=[]
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,79}",str(j.get("topic_id",""))):errors.append("canonical topic ID required")
    if j.get("language")!="en":errors.append("English only until owner changes scope")
    d=j.get("duration_s",0)
    if not isinstance(d,(int,float)) or not 25<=d<=30:errors.append("25–30s")
    sources=j.get("sources",[])
    if not sources or any(not s.get("url","").startswith("https://") or not s.get("claim") for s in sources):errors.append("claim-level HTTPS sources required")
    hooks=j.get("hooks",[])
    if len(hooks)<3 or len(set(str(h).casefold().strip() for h in hooks))<3 or any(not isinstance(h,str) or not 1<=len(h.split())<=9 for h in hooks):errors.append("three distinct hooks <=9 words")
    ids=set()
    for a in j.get("assets",[]):
        aid=a.get("id")
        if not aid or aid in ids:errors.append("duplicate/missing asset id")
        ids.add(aid)
        if a.get("license") not in {"CC0","CC-BY-4.0","Apache-2.0","MIT","OWNER-APPROVED","PEXELS"} or not a.get("creator") or not a.get("source"):
            errors.append("asset rights missing: "+str(aid))
        if check_files:
            try:
                if digest(repo_file(a["path"]))!=a["sha256"]:errors.append("asset SHA mismatch: "+str(aid))
            except (OSError,KeyError,ValueError):errors.append("asset missing: "+str(aid))
    if not ids:errors.append("no documented visual assets")
    last=0;shots=j.get("shots",[])
    if len(shots)<9:errors.append("at least nine distinct semantic beats")
    for i,s in enumerate(shots):
        x=s.get("start");y=s.get("end")
        if not isinstance(x,(int,float)) or not isinstance(y,(int,float)) or not math.isfinite(x+y) or abs(x-last)>.04 or y<=x or y-x>4:errors.append(f"shot {i+1} timing/gap/length invalid")
        else:last=y
        for k in ["visual","new_information","hero_action","camera_reason","transition_reason","spoken_words"]:
            if not str(s.get(k,"")).strip():errors.append(f"shot {i+1} missing {k}")
        if not s.get("asset_ids") or not set(s["asset_ids"]).issubset(ids):errors.append(f"shot {i+1} assets not documented")
    if isinstance(d,(int,float)) and abs(last-d)>.04:errors.append("shotbook does not cover final duration")
    loop=j.get("open_loop",{})
    if not loop.get("question") or not loop.get("answer") or loop.get("payoff_shot")!=len(shots):errors.append("question and final payoff required")
    seams=j.get("seams",[])
    if len(seams)!=max(0,len(shots)-1):errors.append("one seam record per adjacent shot required")
    for i,edge in enumerate(seams,1):
        if i>=len(shots) or edge.get("from")!=i or edge.get("to")!=i+1 or edge.get("at")!=shots[i-1].get("end") or not edge.get("carrier") or not edge.get("motivated_change") or edge.get("opaque_stage") is not True:errors.append(f"seam {i} incomplete")
        if not edge.get("direction_out") or not edge.get("direction_in"):errors.append(f"seam {i} motion direction missing")
        elif edge["direction_out"]!=edge["direction_in"] and not edge.get("direction_change_reason"):errors.append(f"seam {i} unmotivated direction reversal")
    v=j.get("voice",{})
    if v.get("status") not in {"review-ready","approved"} or v.get("male") is not True or not v.get("license") or not v.get("word_times"):errors.append("male voice and actual word times missing")
    elif check_files:
        try:
            if digest(repo_file(v["path"]))!=v["sha256"]:errors.append("voice SHA mismatch")
            if not repo_file(v["word_times"]).is_file():errors.append("word times missing")
        except (OSError,KeyError,ValueError):errors.append("voice missing")
    return errors
def release_blockers(j,hash):
    out=[]
    for k in ("owner","independent","rights","visual","audio","scientific"):
        a=j.get("approvals",{}).get(k,{})
        if a.get("status")!="approved" or a.get("sha256")!=hash:out.append(f"{k} approval for exact output hash missing")
        if k=="independent" and (not isinstance(a.get("score"),(int,float)) or a.get("score",0)<85):out.append("independent score below 85 or unknown")
    return out
def givemotion_inventory(root=ROOT):
    """Verify the explicitly vendored package before invoking Node. No network or fallback."""
    base=root/"tools/givemotion/package";manifest=root/"tools/givemotion-inventory.json"
    try:lock=load(manifest)
    except (OSError,ValueError):return {"pass":False,"code":"INVENTORY_MISSING","scope":"source only; no renderer run"}
    if not isinstance(lock,dict) or lock.get("schema")!="dot.givemotion.inventory.v1" or lock.get("version")!="0.1.9" or not isinstance(lock.get("files"),list):return {"pass":False,"code":"INVENTORY_INVALID","scope":"source only; no renderer run"}
    rows=lock["files"];expected=lock.get("expected_files");paths=[x.get("path") for x in rows if isinstance(x,dict)]
    if len(paths)!=len(rows) or len(paths)!=expected or len(set(p for p in paths if isinstance(p,str)))!=len(paths) or not {"package.json","src/cli.js"}.issubset(set(p for p in paths if isinstance(p,str))):return {"pass":False,"code":"INVENTORY_INVALID","scope":"source only; no renderer run"}
    missing=[];mismatch=[];invalid=[]
    if base.is_symlink():return {"pass":False,"code":"PACKAGE_SYMLINK","scope":"source only; no renderer run"}
    for row in rows:
        name=row['path'];rel=pathlib.PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or not name or rel.as_posix()!=name:invalid.append(name);continue
        p=base/name
        if any(q.is_symlink() for q in [p,*[base.joinpath(*rel.parts[:i]) for i in range(1,len(rel.parts))]]) or not p.resolve().is_relative_to(base.resolve()):invalid.append(name);continue
        if not p.is_file():missing.append(name);continue
        try:
            if p.stat().st_size!=row.get('bytes') or digest(p)!=row.get('sha256'):mismatch.append(name)
        except OSError:mismatch.append(name)
    extras=[]
    if base.is_dir():extras=sorted(p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file() and p.relative_to(base).as_posix() not in paths)
    ok=not(missing or mismatch or invalid or extras)
    return {"pass":ok,"code":"SOURCE_COMPLETE" if ok else "GIVEMOTION_INCOMPLETE_OR_CHANGED","version":lock['version'],"expected_files":expected,"verified_files":expected-len(missing)-len(mismatch)-len(invalid),"missing":missing,"mismatched":mismatch,"invalid_paths":invalid,"unexpected_files":extras,"scope":"source inventory only; does not establish browser/model installation or renderer execution"}
def gm(*a):
    status=givemotion_inventory(ROOT)
    if not status['pass']:return subprocess.CompletedProcess(['givemotion',*a],78,'',json.dumps(status,ensure_ascii=False,indent=2))
    tool=ROOT/"tools/givemotion/package/src/cli.js"
    env={**os.environ,"GIVEMOTION_CACHE":os.environ.get("GIVEMOTION_CACHE",str(ROOT/".cache/givemotion"))}
    return run(["node",tool,*a],env=env)
def review(j,video):
    p=run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate","-of","json",video]); tech=[]
    if p.returncode:return {"pass":False,"errors":["ffprobe failed"],"release":False}
    info=json.loads(p.stdout);streams=info.get("streams",[]);v=next((x for x in streams if x["codec_type"]=="video"),{});audio=[x for x in streams if x["codec_type"]=="audio"]
    if (v.get("width"),v.get("height"),v.get("r_frame_rate"),v.get("codec_name"),v.get("pix_fmt"))!=(1080,1920,"30/1","h264","yuv420p"):tech.append("wrong video specification")
    if len(audio)!=1 or audio[0].get("codec_name")!="aac" or audio[0].get("sample_rate")!="48000":tech.append("missing/wrong single AAC 48kHz stream")
    if not 25<=float(info["format"]["duration"])<=30:tech.append("duration wrong")
    if run(["ffmpeg","-v","error","-i",video,"-f","null","-"]).returncode:tech.append("decode error")
    au=run(["ffmpeg","-hide_banner","-i",video,"-af","ebur128=peak=true","-vn","-f","null","-"])
    loud=re.findall(r"I:\s*(-?[\d.]+) LUFS",au.stderr);peak=re.findall(r"Peak:\s*(-?[\d.]+) dBFS",au.stderr)
    if not loud or not -14.5<=float(loud[-1])<=-13.5:tech.append("loudness outside -14 +/-0.5 or unknown")
    if not peak or float(peak[-1])>-1.0:tech.append("true peak too high or unknown")
    qa={}
    for n in ["scene_pulse","motion_guard","analyze_reel","deliver_guard"]:
        q=run([sys.executable,ROOT/"qa"/(n+".py"),video])
        try:qa[n]=json.loads(q.stdout)
        except ValueError:qa[n]={"error":q.stderr[-500:] or "invalid tool output","pass":False}
        value=qa[n]
        bad=any(not x.get("ok",False) for x in value) if isinstance(value,list) else (value.get("pass") is False or value.get("red_lines") or value.get("error"))
        if q.returncode or bad:tech.append(n+" failed")
    # additional shot-list/edge/variety guards require approved planned cuts and human interpretation; preserve separately.
    sha=digest(video);plan=check_plan(j,False);approval=release_blockers(j,sha)
    return {"pass":not (tech or plan),"release":not (tech or plan or approval),"sha256":sha,"errors":tech+plan,"approval_blockers":approval,"qa":qa,"loudness":loud[-1] if loud else None,"true_peak":peak[-1] if peak else None,"note":"Automated tests cannot establish visual quality or pronunciation. Never publish automatically."}
def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="cmd",required=True);doctor=s.add_parser("doctor");doctor.add_argument("--inventory-only",action="store_true")
    a=s.add_parser("plan");a.add_argument("project")
    a=s.add_parser("preview");a.add_argument("project");a.add_argument("composition");a.add_argument("output")
    a=s.add_parser("review");a.add_argument("project");a.add_argument("mp4")
    opt=p.parse_args()
    if opt.cmd=="doctor":
        inventory=givemotion_inventory(ROOT);print(json.dumps(inventory,indent=2),flush=True)
        if not inventory["pass"]:return 78
        if opt.inventory_only:return 0
        r=gm("doctor");print(r.stdout,r.stderr)
        missing_runtime=any(line.startswith(("chrome ","ffmpeg ")) and "not found" in line for line in r.stdout.splitlines())
        return r.returncode or (78 if missing_runtime else 0)
    j=load(opt.project)
    if opt.cmd=="plan":
        e=check_plan(j);print(json.dumps({"pass":not e,"errors":e},indent=2));return bool(e)
    if opt.cmd=="preview":
        e=check_plan(j)
        if e:print(json.dumps({"pass":False,"errors":e},indent=2));return 1
        # Existing tool only; preview not release. Audio is verified by probing afterwards.
        r=gm("render",str(pathlib.Path(opt.composition).resolve()),"--frames","0-90","--workers","1","--gl","swiftshader","-o",str(pathlib.Path(opt.output).resolve()))
        print(r.stdout,r.stderr);return r.returncode
    r=review(j,opt.mp4);print(json.dumps(r,indent=2));return not r["release"]
if __name__=="__main__":sys.exit(main())
