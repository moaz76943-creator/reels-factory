"""rf — Reels Factory CLI.  python3 -m factory.cli <command>"""
import argparse
import json
import pathlib
import subprocess
import sys

from . import policy, learn, tools

ROOT = pathlib.Path(__file__).resolve().parent.parent


def qa(video):
    """Run the vendored analyzer on one video; print red flags + technical score. Needs ffmpeg + numpy."""
    import tempfile, shutil
    an = str(ROOT / "vendor/from-owner-repos/tools/reels_analyzer.py")
    tmp = tempfile.mkdtemp()
    src = pathlib.Path(tmp) / "in"; src.mkdir()
    shutil.copy(video, src)
    out = pathlib.Path(tmp) / "out"
    subprocess.run([sys.executable, an, "inventory", str(src), "--out", str(out)], check=True, capture_output=True)
    subprocess.run([sys.executable, an, "analyze", "--index", str(out / "REELS_INDEX.json"), "--out", str(out)], check=True, capture_output=True)
    d = json.load(open(out / "analysis" / "all_videos.json"))[0]
    flags = d.get("red_flags", [])
    print("technical_score:", d.get("technical_score_100"), "| red_flags:", flags or "none")
    hard = [f for f in flags if f != "NO_AUDIO_TRACK"]
    return 1 if hard else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rf")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    c = sub.add_parser("check", help="validate a reel spec JSON against policies.json")
    c.add_argument("spec")
    v = sub.add_parser("qa", help="red-flag analysis of a rendered video (needs ffmpeg)")
    v.add_argument("video")
    l = sub.add_parser("learn", help="metrics CSV -> winning patterns")
    l.add_argument("csv")
    t = sub.add_parser("tools", help="search capability library under owner policy")
    t.add_argument("--domain", default="reels")
    t.add_argument("--min-score", type=int, default=0)
    t.add_argument("--registry")
    a = ap.parse_args(argv)

    if a.cmd == "status":
        print((ROOT / "knowledge" / "WINNING_PATTERNS.md").read_text(encoding="utf-8")
              if (ROOT / "knowledge" / "WINNING_PATTERNS.md").exists() else "no data yet: run `rf learn`")
        return 0
    if a.cmd == "check":
        errs = policy.check_spec(json.load(open(a.spec, encoding="utf-8")))
        print("PASS" if not errs else "FAIL\n- " + "\n- ".join(errs))
        return 1 if errs else 0
    if a.cmd == "qa":
        return qa(a.video)
    if a.cmd == "learn":
        for k, v in learn.learn(a.csv).items():
            print(k, v)
        return 0
    if a.cmd == "tools":
        for sc, k, lic in tools.search(tools.load_registry(a.registry), a.domain, a.min_score):
            print(f"{sc:>4}  {k}  [{lic}]")
        return 0


if __name__ == "__main__":
    sys.exit(main())
