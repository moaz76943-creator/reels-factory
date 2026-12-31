#!/usr/bin/env python3
"""Zero-cost pinned CPU runtime installer. Verification default; explicitly opt into download."""
from __future__ import annotations
import argparse,hashlib,json,os,platform,re,subprocess,sys,sysconfig,tarfile,tempfile,urllib.request
from email.parser import BytesHeaderParser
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
    try:return subprocess.check_output(args,text=True,stderr=subprocess.STDOUT,timeout=15).splitlines()[0]
    except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired,IndexError):return "MISSING"
def canonical_name(name):
    return re.sub(r"[-_.]+","-",name).lower()
def wanted_packages():

    wanted={}
    for line in (HERE/"requirements-core.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            n,v=line.split("==");wanted[n]=v
    return wanted
def scan_metadata(deps):
    """Read verified directory metadata, never load dependency code."""
    actual={}

    for info in sorted(deps.glob("*.dist-info")):
        meta=info/"METADATA"
        if info.is_symlink() or meta.is_symlink() or not meta.is_file():continue
        if not meta.resolve().is_relative_to(deps.resolve()):continue
        if meta.stat().st_size>4*1024*1024:continue
        with meta.open("rb") as f:headers=BytesHeaderParser().parse(f)
        names=headers.get_all("Name",[]);versions=headers.get_all("Version",[])
        if len(names)!=1 or len(versions)!=1:continue
        actual.setdefault(canonical_name(names[0]),[]).append(versions[0])
    return actual
def package_rows(actual):
    wanted=wanted_packages()
    rows=[]
    for n,v in wanted.items():
        matches=actual.get(canonical_name(n),[])
        observed=matches[0] if len(matches)==1 else "AMBIGUOUS" if matches else "MISSING"
        rows.append({"name":n,"expected":v,"actual":observed,"pass":observed==v})
    return rows
def packages(root):
    return package_rows(scan_metadata(safe(root,"deps")))
def host_metadata():
    # Report ambient interpreter packages separately, never count them as portable cache.
    paths={Path(sysconfig.get_path(n)).resolve() for n in ("purelib","platlib")}
    found={}
    for path in sorted(paths):
        for name,versions in scan_metadata(path).items():found.setdefault(name,[]).extend(versions)
    return package_rows(found)
def browser_receipt(path,lock):
    if path is None:return {"status":"NOT_CHECKED","pass":False}
    row=lock["chromium_executable"]
    ok=verified(path,row) and os.access(path,os.X_OK)
    return {"status":"VERIFIED" if ok else "MISSING_OR_MISMATCH","pass":ok}
def main():
    p=argparse.ArgumentParser();p.add_argument("--cache",type=Path,required=True);p.add_argument("--install",action="store_true");p.add_argument("--install-deps",action="store_true");p.add_argument("--report",type=Path);p.add_argument("--chromium-executable",type=Path);a=p.parse_args()
    root=a.cache.resolve()
    if a.install or a.install_deps:root.mkdir(parents=True,exist_ok=True)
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
    browser=browser_receipt(a.chromium_executable,lk)
    actual={"node":command_version(["node","-v"]),"ffmpeg":command_version(["ffmpeg","-version"]),"python":platform.python_version()}
    versions_ok=actual["node"]==lk["versions"]["node"] and actual["ffmpeg"].startswith(lk["versions"]["ffmpeg_prefix"]) and actual["python"]==lk["versions"]["python"]
    ok=all(x["status"] in {"VERIFIED_EXISTING","DOWNLOADED_VERIFIED"} for x in files) and exe in {"VERIFIED_EXISTING","UNPACKED_VERIFIED"} and all(x["pass"]for x in pkgs) and versions_ok
    report={"pass":ok,"chromium_executable":browser,"reference_runtime_ready":ok and browser["pass"],"files":files,"llama_executable":exe,"core_python_packages":pkgs,"ambient_host_metadata_not_portable_cache":host_metadata(),"versions":actual,"expected_versions":lk["versions"],"versions_match":versions_ok,"scope":"artifact and metadata verification only; package imports, browser execution and reference render are separate; no adoption claim"}
    if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2));raise SystemExit(not ok)
if __name__=="__main__":main()
