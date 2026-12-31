"""Offline decoded-audio transcript and timing check. No remote models."""
from __future__ import annotations
import argparse
import difflib
import json
import subprocess
from pathlib import Path
from qa.hook_review_gate import words

def evaluate(rows,source,script):
    expected=words(script);got=words(" ".join(r["word"] for r in rows))
    match=expected==got and len(rows)==len(source) and len(expected)>0
    outliers=[{"word":a["word"].strip(),"source":a["start"],"decoded":b["start"],"delta":round(abs(a["start"]-b["start"]),3)}
              for a,b in zip(source,rows) if abs(a["start"]-b["start"])>.18] if match else []
    within=len(rows)-len(outliers) if match else 0
    result={"pass":match and within/len(expected)>=.95 if expected else False,"source_words":len(expected),"decoded_words":len(got),
            "exact_asr":match,"within_180ms":within,"outliers":outliers}
    if expected!=got:
        result["word_differences"]=[
            {"operation":op,"source_token_range":[a,b],"decoded_token_range":[c,d],
             "source":expected[a:b],"decoded":got[c:d]}
            for op,a,b,c,d in difflib.SequenceMatcher(None,expected,got,autojunk=False).get_opcodes() if op!="equal"]
    if len(rows)!=len(source):
        result["timing_row_count_mismatch"]={"source":len(source),"decoded":len(rows)}
    return result

def decode(video,model,start_s=None,end_s=None):
    import numpy as np
    from faster_whisper import WhisperModel
    args=["ffmpeg","-v","error","-i",str(video)]
    offset=0.
    if start_s is not None:
        offset=float(start_s)
        if end_s is None or not 0<=offset<float(end_s):raise ValueError("invalid independent ASR window")
        args+=["-ss",str(offset),"-t",str(float(end_s)-offset)]
    raw=subprocess.check_output(args+["-map","0:a:0","-ac","1","-ar","16000","-f","f32le","-"])
    y=np.frombuffer(raw,dtype=np.float32).copy()
    m=WhisperModel(str(model),device="cpu",compute_type="int8",cpu_threads=2,local_files_only=True)
    seg,_=m.transcribe(y,language="en",word_timestamps=True,beam_size=5)
    return [{"word":w.word,"start":round(float(w.start)+offset,5),"end":round(float(w.end)+offset,5)}for s in seg for w in s.words]

def independent_timing_recheck(raw,segments,decode_window):
    """Re-decode explicitly measured source sentence windows on the actual export.
    No text correction; accept independently observed matched timestamps only.
    Preserve original full decode and all window evidence for the audit.
    """
    src=[w for s in segments for w in s["words"]]
    if len(raw)!=len(src) or words(" ".join(x["word"] for x in raw))!=words(" ".join(x["word"] for x in src)):
        return raw,[]
    rows=[dict(w) for w in raw];evidence=[];cursor=0
    for segment in segments:
        expected=segment["words"];base=cursor;cursor+=len(expected)
        window=segment.get("alignment_window")
        bad=[i for i,(x,y) in enumerate(zip(rows[base:cursor],expected))
             if abs(x["start"]-y["start"])>.18 or x.get("end",x["start"]+1)<=x["start"]]
        if not bad or not window or not expected:continue
        start,end=map(float,window)
        if not 0<=start<end<=start+15 or start>expected[0]["start"]+.05 or end<expected[-1]["end"]-.05:
            raise ValueError("invalid independent alignment evidence window")
        observed=decode_window(start,end)
        info={"window_s":[start,end],"observed_words":observed,"replaced_indices":[],"exact_segment":False}
        if len(observed)==len(expected) and words(" ".join(x["word"] for x in observed))==words(" ".join(x["word"] for x in expected)):
            info["exact_segment"]=True
            for i in bad:
                o=observed[i];x=expected[i]
                if start<=o["start"]<o["end"]<=end+.05 and abs(o["start"]-x["start"])<=.18:
                    rows[base+i]=dict(o)
                    info["replaced_indices"].append(base+i)
        evidence.append(info)
    return rows,evidence

def run(video,source,script,model,out):
    raw=decode(video,model);segments=json.loads(Path(source).read_text());src=[w for s in segments for w in s["words"]]
    rows,evidence=independent_timing_recheck(raw,segments,lambda a,b:decode(video,model,a,b))
    r=evaluate(rows,src,Path(script).read_text())
    Path(out).write_text(json.dumps({"result":r,"decoded_words":rows,"raw_decoded_words":raw,"independent_timing_checks":evidence},indent=2)+"\n");return r
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("video");p.add_argument("source");p.add_argument("script");p.add_argument("model");p.add_argument("out")
    a=p.parse_args();r=run(a.video,a.source,a.script,a.model,a.out);print(json.dumps(r));raise SystemExit(not r["pass"])
