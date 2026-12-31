"""Fail weak hooks on observed, decoded evidence (not an audience predictor)."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path
from engine.spoken_tokens import spoken_tokens
CRITERIA=("recognizable_subject","unexpected_event","useful_promise","causal_visual","clarity_and_pacing")
def words(s):return spoken_tokens(s)
def phrase_end(rows,phrase):
    expected=words(phrase);actual=[];times=[]
    for r in rows:
        tokens=words(r["word"])
        actual.extend(tokens);times.extend([float(r["end"])]*len(tokens))
    for i in range(len(actual)-len(expected)+1):
        if expected and actual[i:i+len(expected)]==expected:return times[i+len(expected)-1]
    return None
def evaluate(data):
    errors=[]
    if len(set(data.get("actual_hook_sample_sha256",[])))<3:errors.append("three distinct actual hook samples required")
    if not data.get("selected_hook_sha256") in data.get("actual_hook_sample_sha256",[]):errors.append("selected hook lacks sample")
    idea=data.get("observed",{})
    if not isinstance(idea.get("first_action_s"),(int,float)) or not 0<=idea["first_action_s"]<=.5:errors.append("no actual first action by .5 s")
    if not isinstance(idea.get("result_visible_s"),(int,float)) or not 0<=idea["result_visible_s"]<=1.5:errors.append("contrast/result not clear by 1.5 s")
    if len(str(idea.get("evidence")).strip())<25:errors.append("specific observed visual evidence required")
    if not idea.get("motion_is_causal"):errors.append("mere slide/camera motion does not establish cause")
    spoken_end=phrase_end(data.get("decoded_words",[]),data.get("benefit_phrase",""))
    if spoken_end is None or spoken_end>2:errors.append("spoken benefit not complete by 2.0 s")
    checks=data.get("editorial",{})
    numeric=[]
    for k in CRITERIA:
        row=checks.get(k,{})
        n=row.get("score")
        if not isinstance(n,int) or not 0<=n<=4 or not row.get("evidence"):errors.append("missing scored observed evidence: "+k);continue
        numeric.append(n)
        if n<3:errors.append("weak criterion: "+k)
    score=sum(numeric)
    if len(numeric)!=5 or score<16:errors.append("editorial hook below 16/20")
    return {"pass":not errors,"errors":errors,"spoken_benefit_end_s":spoken_end,"editorial_score":score,"scope":"observed local review; no predicted views or Gemini approval"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("evidence",type=Path);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    r=evaluate(json.loads(a.evidence.read_text()));a.report.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r));raise SystemExit(not r["pass"])
