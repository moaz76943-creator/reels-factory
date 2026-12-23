"""Query the Saleem-AI-Capabilities-Hub registry, filtered by owner policy (license/cost/banned)."""
import json
import subprocess
import sys
from .policy import POLICY

HUB = "moaz76943-creator/Saleem-AI-Capabilities-Hub"


def load_registry(path=None):
    if path:
        return json.load(open(path, encoding="utf-8"))
    out = subprocess.run(["gh", "api", f"repos/{HUB}/contents/registry/capabilities.json",
                          "-H", "Accept: application/vnd.github.raw"], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def search(reg, domain_word="reels", min_score=0):
    banned = POLICY["tools"]["banned"]
    res = []
    for v in reg.get("capabilities", []):
        name = str(v.get("id") or v.get("name", "")).lower()
        if name in banned or domain_word.lower() not in json.dumps(v, ensure_ascii=False).lower():
            continue
        if "FREE" not in str(v.get("cost_classification", "FREE")).upper():
            continue
        sc = v.get("quality_score") or 0
        if isinstance(sc, (int, float)) and sc >= min_score:
            res.append((sc, name, str(v.get("license", "?"))[:40]))
    return sorted(res, reverse=True)
