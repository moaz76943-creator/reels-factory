"""One-command review export. Resume verified identical stages, never publish.
Local raw visual + final voice and ASS are intentional, separate creative inputs."""
from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from engine.segment_repair import digest,spec
from engine.mux_clock import mux_clock
from engine.mobile_review import build,MAX_BYTES
from engine.stage_recipe import fingerprint
from qa.review_asr import run as asr_run
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from audio_builder import check as audio_check

def safe_json(path,obj):
    path=Path(path);tmp=path.with_suffix(".partial.json");tmp.write_text(json.dumps(obj,indent=2)+"\n");tmp.replace(path)

def stage(directory,name,inputs,outputs,fn,recipe=None):
    start=time.monotonic();directory=Path(directory);receipt=directory/(name+".stage.json")
    expected={str(Path(x).resolve()):digest(x) for x in inputs}
    recipe=fingerprint(name) if recipe is None else recipe
    if not recipe.get("sha256"):raise ValueError(f"{name}: missing recipe identity")
    if receipt.exists():
        r=json.loads(receipt.read_text())
        if (r.get("recipe")==recipe and r.get("input_sha256")==expected and r.get("pass") and
            all(Path(x).exists() and digest(x)==r.get("output_sha256",{}).get(str(Path(x).resolve())) for x in outputs)):
            return {**r,"reused":True}
        raise ValueError(f"{name}: stale receipt/output; use a new stage directory")
    if any(Path(x).exists() for x in outputs):raise ValueError(f"{name}: unverified output already exists")
    result=fn()
    if not result.get("pass",False):raise ValueError(f"{name}: failed, retain evidence")
    r={"pass":True,"recipe":recipe,"input_sha256":expected,"output_sha256":{str(Path(x).resolve()):digest(x) for x in outputs},
       "seconds":round(time.monotonic()-start,3),"result":result}
    safe_json(receipt,r);return r

def subprocess_json(args):
    result=subprocess.run(args,capture_output=True,text=True)
    if result.returncode:raise ValueError(result.stdout[-800:] or result.stderr[-800:])
    return json.loads(result.stdout)

def verify(master,mobile,words,script,model,report_dir,expected_frames):
    report_dir=Path(report_dir);report_dir.mkdir(parents=True,exist_ok=True);results={}
    for name,f in (("master",master),("mobile",mobile)):
        info,n=spec(f)
        if n!=expected_frames:raise ValueError(f"{name} frame count mismatch")
        q=subprocess_json([sys.executable,str(ROOT/"qa/blank_frame_guard.py"),str(f)])
        a=audio_check(f);results[name]={"frames":n,"blank":q,"audio":a,"sha256":digest(f)}
        if not q["pass"] or not a["pass"]:raise ValueError(f"{name} decoded gate failed")
    if Path(mobile).stat().st_size>MAX_BYTES:raise ValueError("mobile size exceeds cap")
    mreceipt=Path(mobile).with_suffix(".receipt.json")
    pair=json.loads(mreceipt.read_text())
    if pair.get("source_sha256")!=digest(master) or pair.get("review_sha256")!=digest(mobile):raise ValueError("mobile receipt not bound to master")
    asr=asr_run(master,words,script,model,report_dir/"decoded-asr.json")
    result={"pass":asr["pass"],"master":results["master"],"mobile":results["mobile"],"asr":asr,
            "mobile_bytes":Path(mobile).stat().st_size,"status":"LOCAL_REVIEW_TECHNICAL_ONLY; watch actual frames and reject creative defects; never publish"}
    safe_json(report_dir/"final-review.json",result)
    if not result["pass"]:raise ValueError("decoded ASR or alignment failed")
    return result

def verify_existing(a):
    """Recheck the actual immutable pair after verifier updates; no re-encoding."""
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    master,mobile=map(Path,(a.master,a.mobile))
    model_files=sorted(x for x in Path(a.model).iterdir() if x.is_file())
    if not model_files:raise ValueError("offline ASR model files missing")
    recipe={**fingerprint("verify"),"expected_frames":a.frames}
    result=stage(out,"verify",[master,mobile,mobile.with_suffix(".receipt.json"),
                 a.word_times,a.script,*model_files],
                 [out/"final-review.json",out/"decoded-asr.json"],
                 lambda:verify(master,mobile,a.word_times,a.script,a.model,out,a.frames),recipe=recipe)
    return result

def export(a):
    # Fail before creating any output or spending time encoding if the final
    # verifier's actual runtime is absent. Pin all recipe identities now;
    # the caller must keep this runtime and source stable through the export.
    model_files=sorted(x for x in Path(a.model).iterdir() if x.is_file())
    if not model_files:raise ValueError("offline ASR model files missing")
    recipes={name:fingerprint(name) for name in ("raw","mux","mobile","verify")}
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    raw,voice,ass=map(Path,(a.raw,a.voice,a.ass));master=out/"master.mp4";mobile=out/"mobile.mp4";stages={}
    # Verify pre-mixed audio before any further encoding.
    if not audio_check(voice)["pass"]:raise ValueError("prepared dialogue/Foley fails audio")
    pre=out/"raw-visual.json"
    stages["raw"]=stage(out,"raw",[raw],[pre],lambda:subprocess_json([sys.executable,str(ROOT/"qa/preview_gate.py"),str(raw),"--report",str(pre)]),recipe=recipes["raw"])
    stages["mux"]=stage(out,"mux",[raw,voice,ass],[master],lambda:mux_clock(raw,voice,master,ass,ROOT/"assets/fonts"),recipe=recipes["mux"])
    stages["mobile"]=stage(out,"mobile",[master],[mobile,mobile.with_suffix(".receipt.json")],lambda:{"pass":True,**build(master,mobile)},recipe=recipes["mobile"])
    stages["verify"]=stage(out,"verify",[master,mobile,mobile.with_suffix(".receipt.json"),a.word_times,a.script,*model_files],[out/"final-review.json",out/"decoded-asr.json"],lambda:verify(master,mobile,a.word_times,a.script,a.model,out,spec(raw)[1]),recipe=recipes["verify"])
    safe_json(out/"pipeline.json",{"stages":stages,"publish":False})
    return stages
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--raw");p.add_argument("--voice");p.add_argument("--ass");p.add_argument("--master");p.add_argument("--mobile");p.add_argument("--frames",type=int);p.add_argument("--word-times",required=True);p.add_argument("--script",required=True);p.add_argument("--model",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    if a.master and a.mobile and a.frames:result=verify_existing(a)
    elif a.raw and a.voice and a.ass:result=export(a)
    else:p.error("provide raw/voice/ASS for export or master/mobile/frames for verification")
    print(json.dumps(result))
