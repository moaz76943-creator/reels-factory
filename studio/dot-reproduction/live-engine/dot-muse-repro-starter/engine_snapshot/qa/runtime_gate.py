"""Fail closed on renderer runtime exceptions in Givemotion check JSON."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

BLOCKING_CODES = {"script-error", "page-error", "console-error"}

def evaluate(report: dict) -> dict:
    if not isinstance(report, dict) or not isinstance(report.get("issues"), list):
        return {"pass": False, "reason": "missing renderer report", "errors": []}
    issues = report["issues"]
    errors = [i for i in issues if i.get("severity") == "error" or i.get("code") in BLOCKING_CODES]
    clean = report.get("ok") is True and report.get("errors") == 0 and not errors
    return {"pass": clean, "reason": "clean sampled runtime" if clean else "renderer exceptions or check errors", "errors": errors,
            "scope": "sampled preflight, not proof of every frame or creative quality"}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("report", type=Path)
    a = p.parse_args()
    try:
        result = evaluate(json.loads(a.report.read_text()))
    except (OSError, ValueError):
        result = {"pass": False, "reason": "unreadable renderer report"}
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result["pass"] else 1)
