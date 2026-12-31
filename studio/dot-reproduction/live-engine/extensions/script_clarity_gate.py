"""Deterministic first-pass readability guard, not a creative approval score."""
from __future__ import annotations
import json, re, argparse
from pathlib import Path

def inspect(script: str, summary_ar: str, terms: list[dict] | None=None) -> dict:
    sentences=[s.strip() for s in re.split(r'(?<=[.!?])\s+',script.strip()) if s.strip()]
    counts=[len(re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+",s)) for s in sentences]
    defects=[]
    if not sentences: defects.append("empty script")
    if counts and max(counts)>18:
        defects.append("sentence exceeds 18 words: split into one idea per sentence")
    if sentences and counts[0]>9:
        defects.append("opening sentence exceeds 9 words")
    summary_words=len(summary_ar.split())
    if not 3<=summary_words<=25:
        defects.append("provide a single short Arabic plain-language takeaway (3–25 words)")
    for entry in terms or []:
        term=entry.get("term","").lower().strip()
        meaning=entry.get("explain_before","").lower().strip()
        text=script.lower()
        start=text.find(term) if term else -1
        explain=text.find(meaning) if meaning else -1
        if start>=0 and not (0<=explain<start):
            defects.append(f"explain {term!r} plainly before naming it")
    return {"pass":not defects,"sentence_word_counts":counts,
            "arabic_takeaway_word_count":summary_words,"defects":defects,
            "scope":"readability checks only; human must judge topic value, accuracy, visuals and comprehension"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--script",type=Path,required=True)
    p.add_argument("--takeaway-ar",required=True)
    p.add_argument("--terms",type=Path)
    a=p.parse_args()
    r=inspect(a.script.read_text(),a.takeaway_ar,json.loads(a.terms.read_text()) if a.terms else None)
    print(json.dumps(r,ensure_ascii=False))
    raise SystemExit(not r["pass"])
