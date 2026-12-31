"""Editorial motion gate: a mechanical pass can still contain freeze-burst cycles.

Use only on the decoded QA report for the exact preview or master being reviewed.
This is a stricter workflow rule, not proof of dropped encoder frames or virality.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

def check(report: dict) -> dict:
    motion=report.get("metrics",{}).get("motion",{})
    cycles=motion.get("stutter_cycles")
    windows=motion.get("stutter_windows")
    errors=[]
    if report.get("pass") is not True:
        errors.append("base mechanical QA failed")
    if type(cycles) is not int or cycles<0 or not isinstance(windows,list) or len(windows)!=cycles:
        errors.append("missing or inconsistent measured freeze-burst evidence")
    elif cycles:
        errors.append("freeze-burst cycles detected; correct the identified quiet-to-cut intervals")
    return {"pass":not errors,"stutter_cycles":cycles,"stutter_windows":windows,
            "errors":errors,"scope":"decoded visual QA, zero freeze-burst cycles required; independent creative review still required"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=check(json.loads(a.report.read_text()))
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
    raise SystemExit(0 if result["pass"] else 1)
