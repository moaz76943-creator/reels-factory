"""Plan-level visual novelty gate. Pixel-motion passing is not visual novelty.
Every beat needs a different physical observation and a verifiable visual
outcome. This is a declared plan gate, not an automatic semantic certification.
"""
import argparse,json
from pathlib import Path

TYPES={"physical_change","comparison","mechanism_reveal","material_detail","result"}
def check(plan):
    errs=[]
    shots=plan.get("beats",[])
    duration=plan.get("duration_s",0)
    if not 25<=duration<=30:errs.append("duration must be 25–30s")
    if len(shots)<8:errs.append("at least 8 distinct visual beats")
    end=0; names=set(); observations=set(); states=set()
    for i,s in enumerate(shots):
        label=f"beat {i+1}"
        a,b=s.get("start_s",0),s.get("end_s",0)
        if abs(a-end)>.05 or not 0<b-a<=3.5:errs.append(label+": timeline gap/overlap or long beat")
        end=b
        comp=s.get("composition_id","").strip()
        obs=s.get("observable_event","").strip().lower()
        state=s.get("visual_state","").strip().lower()
        composition=s.get("source_id","").strip()
        if not comp or comp in names:errs.append(label+": repeated/missing composition")
        if not obs or obs in observations:errs.append(label+": repeated/missing physical observation")
        if not state or not composition or (composition,state) in states:errs.append(label+": repeated/missing source state")
        if s.get("event_type") not in TYPES:errs.append(label+": no actual visual event (camera-only is not accepted)")
        if not s.get("evidence_probe","").strip():errs.append(label+": missing actual frame evidence criterion")
        names.add(comp);observations.add(obs);states.add((composition,state))
    if abs(end-duration)>.05:errs.append("incomplete timeline")
    if shots and shots[0].get("end_s",99)>2:errs.append("hook must demonstrate surprise by 2s")
    return {"pass":not errs,"errors":errs,"beats":len(shots),"scope":"plan-level only; inspect actual frames for novelty before delivery"}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan");a=p.parse_args()
    r=check(json.loads(Path(a.plan).read_text()))
    print(json.dumps(r,indent=2));raise SystemExit(0 if r["pass"] else 1)
