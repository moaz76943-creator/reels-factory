"""Learning loop: metrics CSV -> knowledge/learned.json -> knowledge/WINNING_PATTERNS.md."""
import csv
import json
import pathlib
import collections
import datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
K = ROOT / "knowledge"


def score(r):
    # Retention dominates; shares/saves per 1k views are the distribution signal.
    views = max(int(r["views"]), 1)
    return float(r["avg_watch_pct"]) * 0.6 + (int(r["shares"]) + int(r["saves"])) / views * 1000 * 0.4


def learn(csv_path: str) -> dict:
    rows = [r for r in csv.DictReader(open(csv_path, encoding="utf-8")) if r.get("views", "").strip() not in ("", "UNKNOWN")]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["hook_type"]].append(score(r))
    table = {k: {"n": len(v), "score": round(sum(v) / len(v), 2)} for k, v in by.items()}
    ranked = sorted(table.items(), key=lambda x: -x[1]["score"])
    K.mkdir(exist_ok=True)
    (K / "learned.json").write_text(json.dumps({"updated": str(datetime.date.today()), "hooks": table}, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# أنماط رابحة (يُولَّد تلقائيًا بـ `rf learn` — لا تعدّله يدويًا)", ""]
    for i, (k, v) in enumerate(ranked, 1):
        flag = "" if v["n"] >= 5 else "  (عينة صغيرة: <5، لا تعتمد عليها)"
        lines.append(f"{i}. **{k}** — score {v['score']} (n={v['n']}){flag}")
    (K / "WINNING_PATTERNS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return table
