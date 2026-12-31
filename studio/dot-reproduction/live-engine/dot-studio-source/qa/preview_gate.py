"""Fail closed on actual visual-only audition before high-resolution production."""
import argparse
import json
import time
import subprocess
from fractions import Fraction
from pathlib import Path
from scene_pulse import sample_diffs, diffs_from_bytes, analyze as pulse
from motion_guard import sample, sample_from_bytes, analyze as motion
from ssim_guard import analyze as freeze, analyze_bytes as freeze_bytes
from blank_frame_guard import inspect as blank, inspect_bytes as blank_bytes
from shared_decode import decode
from qa.repeated_composition_advisory import rank as rank_pairs, inspect as inspect_pairs

def combine(results):
    keys = {"pulse", "motion", "freeze", "blank"}
    return set(results) == keys and all(x.get("pass") is True for x in results.values())

def cadence_check(video, required_fps):
    meta=json.loads(subprocess.check_output(
        ["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=r_frame_rate,avg_frame_rate","-of","json",str(video)],text=True))
    stream=meta["streams"][0]
    nominal,average=Fraction(stream["r_frame_rate"]),Fraction(stream["avg_frame_rate"])
    target=Fraction(str(required_fps))
    if target<=0:raise ValueError("required cadence must be positive")
    # Both nominal and average must match; a duplicated/converted preview is not
    # evidence of native renderer cadence, so caller must render this FPS.
    passed=nominal==target and average==target
    return {"pass":passed,"nominal_fps":str(nominal),"avg_fps":str(average),"required_fps":str(target),
            "scope":"Cadence metadata only. Render preview at intended native FPS; never upsample a low-FPS preview to pass."}

def inspect(video, shared=True, cuts=None, required_fps=None):
    started = time.monotonic()
    if shared:
        sampled = decode(video)
        diffs = diffs_from_bytes(sampled["pulse"])
        means, steps = sample_from_bytes(sampled["motion"])
    else:
        diffs = sample_diffs(video)
        means, steps = sample(video)
    results = {
        "pulse": pulse(diffs, max_gap=4.0) if diffs else {"pass": False, "defects": ["no frames"]},
        "motion": motion(means, steps) if means else {"pass": False, "defects": ["no frames"]},
        "freeze": freeze_bytes(sampled["freeze"]) if shared else freeze(video),
        "blank": blank_bytes(sampled["blank"]) if shared else blank(video)
    }
    report = {"pass": combine(results), "metrics": results,
              "scope": "decoded audition only; not final or creative approval"}
    if cuts is not None:
        try:
            report["composition_advisory"] = rank_pairs(sampled["motion"], cuts) if shared else inspect_pairs(video, cuts)
        except Exception as e:
            report["composition_advisory"] = {"error": str(e)[:300], "scope": "advisory unavailable; manual creative review still required"}
    if required_fps is not None:
        report["cadence"] = cadence_check(video, required_fps)
        report["pass"] = report["pass"] and report["cadence"]["pass"]
    report["seconds"] = round(time.monotonic()-started, 2)
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--report", required=True)
    p.add_argument("--serial", action="store_true", help="reference four independent decodes")
    p.add_argument("--cuts", help="optional actual director cut times as JSON array; ranks shot similarities without creative pass")
    p.add_argument("--required-fps", type=int, help="final motion preflight: actual native production cadence, not a resampled preview")
    a = p.parse_args()
    try:
        report = inspect(a.video, shared=not a.serial, cuts=json.loads(a.cuts) if a.cuts else None,required_fps=a.required_fps)
    except Exception as e:
        report = {"pass": False, "error": str(e)[:300]}
    Path(a.report).write_text(json.dumps(report, indent=2))
    print(json.dumps(report))
    raise SystemExit(0 if report["pass"] else 1)
