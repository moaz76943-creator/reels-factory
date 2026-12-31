"""Reassemble independently encoded Givemotion parts after replacing only
the damaged ones. Fail closed on clock/spec/count or decoded-frame mismatch.
Input parts and previous master are preserved. No caption/audio mux here."""
import argparse
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

def run(cmd):
    return subprocess.check_output(cmd, text=True, stderr=subprocess.PIPE)

def spec(path):
    r=json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
       "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames",
       "-of","json",str(path)]))["streams"][0]
    n=int(r.pop("nb_frames"))
    if r["codec_name"]!="h264" or r["pix_fmt"]!="yuv420p" or n<1:
        raise ValueError("unsupported segment format")
    return r,n

def decoded_hashes(path):
    text=run(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-an","-f","framemd5","-"])
    return [line.rsplit(",",1)[1].strip() for line in text.splitlines() if line and not line.startswith("#")]

def digest(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def repair(parts,replacements,out):
    started=time.monotonic();parts=Path(parts).resolve();out=Path(out).resolve()
    orig=sorted(parts.glob("part-*.mp4"))
    if not orig or out.exists() or out in orig:raise ValueError("missing cached parts or output exists")
    if not replacements or any(i<0 or i>=len(orig) for i in replacements):raise ValueError("invalid replacement indexes")
    actual=[Path(replacements.get(i,p)).resolve() for i,p in enumerate(orig)]
    expected=[];reports=[];total=0;baseline=spec(orig[0])[0]
    for i,(old,new) in enumerate(zip(orig,actual)):
        a,an=spec(old);b,bn=spec(new)
        if a!=baseline or b!=baseline or an!=bn:raise ValueError(f"part {i} spec/frame count mismatch")
        oldsha=digest(old);newsha=digest(new);hashes=decoded_hashes(new)
        if len(hashes)!=bn:raise ValueError(f"part {i} decoded frame count mismatch")
        expected.extend(hashes);total+=bn
        reports.append({"index":i,"frames":bn,"old_sha":oldsha,"selected_sha":newsha,
                        "replaced":i in replacements})
    # The concat list lives next to output and never references untrusted paths.
    if any("'" in str(p) or "\n" in str(p) for p in actual):raise ValueError("unsafe path")
    temp=out.with_suffix(".partial.mp4")
    try:
        with tempfile.NamedTemporaryFile(mode="w",suffix=".txt",dir=out.parent,delete=True) as f:
            f.write("\n".join("file '"+str(p)+"'" for p in actual));f.flush()
            subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f.name,"-map","0:v:0","-an","-c","copy","-movflags","+faststart",str(temp)],check=True)
        if spec(temp)!=(baseline,total):raise ValueError("output spec mismatch")
        received=decoded_hashes(temp)
        if received!=expected:raise ValueError("output frame hashes differ from selected decoded parts")
        for row,p in zip(reports,orig):
            if digest(p)!=row["old_sha"]:raise ValueError("original part changed")
        temp.replace(out)
        report={"pass":True,"frame_count":total,"parts":reports,"replaced_parts":len(replacements),
                "unchanged_parts":len(orig)-len(replacements),"output_sha256":digest(out),
                "decoded_all_frames_match_selected_parts":True,"seconds":round(time.monotonic()-started,3),
                "scope":"raw visual only; complete final audio/captions/mechanical/creative QA still required"}
        out.with_suffix(".repair.json").write_text(json.dumps(report,indent=2));return report
    finally:
        if temp.exists():temp.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("parts");p.add_argument("replacements",help="JSON map of zero-based part indexes to paths");p.add_argument("output");a=p.parse_args()
    print(json.dumps(repair(a.parts,{int(k):v for k,v in json.loads(Path(a.replacements).read_text()).items()},a.output),indent=2))
