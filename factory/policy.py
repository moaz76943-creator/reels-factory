"""Policy engine: validates a reel spec against policies.json."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
POLICY = json.loads((ROOT / "policies.json").read_text(encoding="utf-8"))


def check_spec(spec: dict, policy: dict = POLICY) -> list[str]:
    """Return a list of violations (empty list = pass)."""
    errs = []
    scenes = spec.get("scenes", [])
    total = sum(float(s.get("seconds", 0)) for s in scenes)
    d = policy["duration_s"]
    kind = spec.get("kind", "short")
    lo = d["cultural_min"] if kind == "cultural" else d["min"]
    if total < lo:
        errs.append(f"duration {total:.1f}s < min {lo}s for kind={kind}")
    if total > d["short_max"]:
        errs.append(f"duration {total:.1f}s > max {d['short_max']}s")
    if scenes and float(scenes[0].get("seconds", 0)) > policy["hook_max_s"] + 1:
        errs.append("hook scene too long (first scene should land within ~2s)")
    lo_c, hi_c = policy["visual_change_every_s"]
    for i, s in enumerate(scenes[1:-1], start=2):
        if float(s.get("seconds", 0)) > hi_c + 1.5:
            errs.append(f"scene {i} lasts {s['seconds']}s: add a visual change (target {lo_c}-{hi_c}s)")
    if spec.get("music"):
        errs.append("background music is forbidden")
    for tool in spec.get("tools", []):
        if tool.lower() in policy["tools"]["banned"]:
            errs.append(f"banned tool: {tool}")
    if spec.get("publish") == "auto" and policy["publish"]["requires_owner_approval"]:
        errs.append("auto-publish forbidden: owner approval required")
    if not spec.get("hook"):
        errs.append("missing hook text")
    if not spec.get("cta") and kind != "cultural":
        errs.append("missing CTA")
    return errs
