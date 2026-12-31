"""Reject production plans that are not assigned to this repository.
A reservation is not a factual/creative approval. This gate detects exact
topic/draft collisions; semantic similarity still needs human review.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

def validate(registry: dict, queue: dict, repo: str, topic: str) -> dict:
    rows=registry.get("assignments", [])
    ids=[r["id"] for r in rows]
    hashes=[r["script_sha256"] for r in rows]
    titles=[r["title_ar"].strip().casefold() for r in rows]
    if len(ids)!=len(set(ids)) or len(hashes)!=len(set(hashes)) or len(titles)!=len(set(titles)):
        raise ValueError("central registry contains duplicate assignments, script or title")
    if topic in {r["id"] for r in registry.get("hold", [])}:
        raise ValueError("topic is held; do not render")
    matches=[r for r in rows if r["id"]==topic]
    if len(matches)!=1 or matches[0]["repo"]!=repo:
        raise ValueError("topic belongs to a different repository or is not reserved")
    row=matches[0]
    if queue.get("repository")!=repo:
        raise ValueError("queue does not belong to this repository")
    scripts=[s for s in queue.get("scripts", []) if s["id"]==topic]
    if len(scripts)!=1:
        raise ValueError("topic missing or duplicated in exclusive queue")
    s=scripts[0]
    digest=hashlib.sha256(s["voice_script_en"].encode()).hexdigest()
    if digest!=row["script_sha256"] or s["title_ar"]!=row["title_ar"]:
        raise ValueError("draft revision differs from central reservation")
    return {"pass":True,"repo":repo,"topic":topic,"script_sha256":digest,
            "scope":"exact assignment only; source, semantic conflict and approval still required"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--registry",type=Path,required=True)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--repo",required=True)
    p.add_argument("--topic",required=True)
    a=p.parse_args()
    try:
        print(json.dumps(validate(json.loads(a.registry.read_text()),json.loads(a.queue.read_text()),a.repo,a.topic)))
    except (ValueError, KeyError, TypeError) as e:
        print(json.dumps({"pass":False,"error":str(e)}))
        raise SystemExit(1)
