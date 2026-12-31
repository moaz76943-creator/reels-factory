#!/usr/bin/env python3
"""Zero-cost pinned CPU runtime installer. Verification default; explicitly opt into download."""
from __future__ import annotations
import argparse,hashlib,json,os,platform,re,subprocess,sys,tarfile,tempfile,urllib.request
from pathlib import Path

HERE=Path(__file__).resolve().parent
def sha(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def safe(root:Path,value:str)->Path:
    p=(root/value).resolve()
    if not p.is_relative_to(root.resolve()):raise ValueError("runtime path escapes cache")
    return p
def verified(path:Path,row:dict)->bool:
    return path.is_file() and path.stat().st_size==row["bytes"] and sha(path)==row["sha256"]
def download(root:Path,row:dict):
    p=safe(root,row["path"])
    if verified(p,row):return "VERIFIED_EXISTING"
    if p.exists():raise ValueError(f"existing file hash differs; preserve and inspect: {row['path']}")
    url=row["url"]
    if not url.startswith(("https://github.com/ggml-org/llama.cpp/releases/download/","https://huggingface.co/ggml-org/Kokoro-82M-GGUF/resolve/","https://huggingface.co/Systran/faster-whisper-tiny.en/resolve/","https://registry.npmjs.org/@sparticuz/chromium/-/")):
        raise ValueError("download source not allowlisted")
    p.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
            temp=Path(f.name)
            req=urllib.request.Request(url,headers={"User-Agent":"DotStudioPinnedBootstrap/1"})
            with urllib.request.urlopen(req,timeout=90) as response:
                if not response.geturl().startswith("https://"):raise ValueError("non-HTTPS redirected download")
                size=0
                while True:
                    b=response.read(1<<20)
                    if not b:break
                    size+=len(b)
                    if size>row["bytes"]:raise ValueError("download exceeds pinned byte count")
                    f.write(b)
            f.flush();os.fsync(f.fileno())
        if not verified(temp,row):raise ValueError("download SHA256/size mismatch")
        temp.replace(p);return "DOWNLOADED_VERIFIED"
    finally:
        if temp and temp.exists():temp.unlink()
def unpack_llama(root:Path,lock:dict,install:bool):
    target=safe(root,lock["runtime_executable"]["path"])
    if target.is_file() and sha(target)==lock["runtime_executable"]["sha256"]:return "VERIFIED_EXISTING"
    if target.exists():raise ValueError("existing llama executable changed")
    if not install:return "MISSING"
    archive=safe(root,"kokoro-native-lab/llama-cpu.tar.gz")
    row=next(x for x in lock["files"] if x["path"]=="kokoro-native-lab/llama-cpu.tar.gz")
    if not verified(archive,row):raise ValueError("llama archive unverified")
    parent=target.parent.parent
    if target.parent.exists():raise ValueError("preserve existing partial llama directory")
    with tempfile.TemporaryDirectory(dir=parent) as d:
        root_tmp=Path(d)
        with tarfile.open(archive) as tf:
            # Python data filter rejects unsafe paths/links and device entries.
            tf.extractall(root_tmp,filter="data")
        unpacked=root_tmp/target.parent.name/target.name
        if not unpacked.is_file() or sha(unpacked)!=lock["runtime_executable"]["sha256"]:raise ValueError("executable hash mismatch")
        (root_tmp/target.parent.name).rename(target.parent)
    return "UNPACKED_VERIFIED"
def command_version(args):
    try:return subprocess.check_output(args,text=True,stderr=subprocess.STDOUT).splitlines()[0]
    except (OSError,subprocess.CalledProcessError):return "MISSING"
def packages(root):
    wanted={}
    for line in (HERE/"requirements-core.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            n,v=line.split("==");wanted[n]=v
    script="import json,importlib.metadata as m,sys; ns=json.loads(sys.argv[1]); d={};\nfor n in ns:\n try:d[n]=m.version(n)\n except m.PackageNotFoundError:d[n]='MISSING'\nprint(json.dumps(d))"
    env={**os.environ,"PYTHONPATH":str(root/"deps")+os.pathsep+os.environ.get("PYTHONPATH","")}
    actual=json.loads(subprocess.check_output([sys.executable,"-c",script,json.dumps(list(wanted))],env=env,text=True))
    return [{"name":n,"expected":v,"actual":actual[n],"pass":actual[n]==v}for n,v in wanted.items()]
def main():
    p=argparse.ArgumentParser();p.add_argument("--cache",type=Path,required=True);p.add_argument("--install",action="store_true");p.add_argument("--install-deps",action="store_true");p.add_argument("--report",type=Path);a=p.parse_args()
    root=a.cache.resolve();root.mkdir(parents=True,exist_ok=True)
    lk=json.loads((HERE/"runtime-lock.json").read_text())
    if sys.platform!="linux" or platform.machine() not in ("x86_64","AMD64"):raise SystemExit("Pinned runtime requires Linux x86_64. Do not render on phone.")
    files=[]
    for row in lk["files"]:
        try:status=download(root,row) if a.install else "VERIFIED_EXISTING" if verified(safe(root,row["path"]),row) else "MISSING_OR_MISMATCH"
        except (OSError,ValueError) as e:status="BLOCKED: "+type(e).__name__
        files.append({"path":row["path"],"status":status})
    try:exe=unpack_llama(root,lk,a.install)
    except (OSError,ValueError,tarfile.TarError) as e:exe="BLOCKED: "+type(e).__name__
    if a.install_deps:
        dest=root/"deps";dest.mkdir(exist_ok=True)
        subprocess.run([sys.executable,"-m","pip","--isolated","install","--no-input","--disable-pip-version-check","--only-binary=:all:","--index-url","https://pypi.org/simple","--target",str(dest),"-r",str(HERE/"requirements-core.txt")],check=True)
    pkgs=packages(root)
    actual={"node":command_version(["node","-v"]),"ffmpeg":command_version(["ffmpeg","-version"]),"python":platform.python_version()}
    versions_ok=actual["node"]==lk["versions"]["node"] and actual["ffmpeg"].startswith(lk["versions"]["ffmpeg_prefix"]) and actual["python"]==lk["versions"]["python"]
    ok=all(x["status"] in {"VERIFIED_EXISTING","DOWNLOADED_VERIFIED"} for x in files) and exe in {"VERIFIED_EXISTING","UNPACKED_VERIFIED"} and all(x["pass"]for x in pkgs) and versions_ok
    report={"pass":ok,"files":files,"llama_executable":exe,"core_python_packages":pkgs,"versions":actual,"versions_match":versions_ok,"scope":"runtime verification only; run studio.py check and reference render to prove adoption"}
    if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2));raise SystemExit(not ok)
if __name__=="__main__":main()
