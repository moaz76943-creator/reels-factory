"""Owner gate: practical value + source + a testable opening. Scores are
editorial hypotheses, not audience data or a prediction of virality."""
import argparse,json,re
from pathlib import Path
FIELDS={"daily_relevance","actionability","benefit","evidence"}
CATEGORIES={"money_energy","home_maintenance","daily_errors","practical_technology","time_saving","culture_infrastructure","culture_science","culture_resources","culture_measurement","culture_transport"}
# Owner 2026-12-31 15:50 Amman: cultural subjects only; old language/low-value door topics held.
REJECTED_TOPIC_IDS={"english_how_long_does_it_take","english_borrow_vs_lend","measure_delivery_route_before_ordering_furniture"}
def check(plan):
    errors=[]
    if plan.get("category") not in CATEGORIES: errors.append("no owner-approved cultural or practical-life category")
    topic=str(plan.get("topic_id","")).lower()
    if topic in REJECTED_TOPIC_IDS or topic.startswith("english_") or plan.get("channel_candidate")=="Learn English Daily":errors.append("owner rejected language/door subject")
    if not plan.get("viewer_problem","").strip():errors.append("missing everyday viewer problem")
    if not plan.get("viewer_action","").strip():errors.append("missing safe actionable takeaway")
    if not plan.get("benefit","").strip():errors.append("missing concrete consequence or value")
    if not plan.get("caveat","").strip():errors.append("missing limits and safety caveat")
    sources=plan.get("sources",[])
    if not sources or not all(isinstance(x,dict) and x.get("url","").startswith("https://") and x.get("supports","").strip() for x in sources):
        errors.append("missing source evidence; claims must be checked")
    rates=plan.get("editorial_relevance",{})
    vals=[]
    for k in FIELDS:
        a=rates.get(k,{})
        s=a.get("score",0)
        if type(s) is not int or not 3<=s<=5 or not a.get("reason","").strip():
            errors.append("weak or unsupported editorial rating: "+k)
        else:vals.append(s)
    if sum(vals)<16:errors.append("relevance below 16/20")
    hooks=plan.get("hooks",[])
    if len(hooks)<3 or len({h.get("line","").lower().strip() for h in hooks})!=len(hooks):
        errors.append("three distinct hook alternatives required")
    for h in hooks:
        if not 2<=len(h.get("line","").split())<=12:errors.append("hook spoken line must be 2–12 words")
        if not h.get("visual_event","").strip() or not h.get("surprise","").strip():
            errors.append("hook must demonstrate unexpected physical event")
        if not 0<=h.get("event_start_s",99)<=.5 or not 0<h.get("event_visible_s",99)<=2:
            errors.append("hook action at frame zero/first half-second, visible by 2s")
    choice=plan.get("selected_hook")
    if choice not in [h.get("id") for h in hooks]:errors.append("no selected hook")
    if not plan.get("hook_selection_reason","").strip():errors.append("no hook selection hypothesis")
    if not 0<plan.get("benefit_clear_by_s",99)<=3:errors.append("practical benefit must be evident by 3s")
    if not plan.get("english_script","").strip():errors.append("missing English narration")
    if len(re.findall(r"[\u0600-\u06ff]",plan.get("arabic_translation","")))<40:
        errors.append("missing full Arabic translation for direct chat handoff")
    return {"pass":not errors,"errors":errors,"practical_score":sum(vals),
            "scope":"editorial planning only. Actual hook audition and human frame review must pass. No prediction of views."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan");a=p.parse_args()
    r=check(json.loads(Path(a.plan).read_text()))
    print(json.dumps(r,indent=2));raise SystemExit(0 if r["pass"] else 1)
