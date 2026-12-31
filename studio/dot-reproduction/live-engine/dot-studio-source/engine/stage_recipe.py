"""Conservative, stage-specific fingerprints for reproducible review receipts.

A version fingerprint is not a license or quality proof. Existing receipts
without this schema are evidence only, not safe cache hits. Never delete media.
"""
from __future__ import annotations
import hashlib
import importlib.metadata
import json
import platform
import shutil
import subprocess
from pathlib import Path
from engine.segment_repair import digest

ROOT = Path(__file__).resolve().parents[1]
COMMON = ("engine/stage_recipe.py", "engine/review_export.py", "engine/segment_repair.py")
RECIPES = {
    "raw": (("qa/preview_gate.py", "qa/shared_decode.py", "qa/scene_pulse.py",
             "qa/motion_guard.py", "qa/ssim_guard.py", "qa/blank_frame_guard.py"),
            ("numpy", "scipy")),
    "mux": (("engine/mux_clock.py",), ()),
    "mobile": (("engine/mobile_review.py",), ()),
    "verify": (("qa/blank_frame_guard.py", "qa/review_asr.py", "qa/hook_review_gate.py",
                "engine/audio_builder.py", "engine/batch.py", "studio.py",
                "qa/relevance_hook_gate.py", "qa/visual_story_guard.py", "engine/mobile_review.py"),
               ("numpy", "faster-whisper", "ctranslate2", "tokenizers", "av", "onnxruntime")),
}

def runtime(packages, executables=("ffmpeg", "ffprobe")):
    """Capture concrete binary identity and dependency versions, fail closed."""
    bins = {}
    for name in executables:
        path = shutil.which(name)
        if not path:
            raise ValueError(f"missing required executable: {name}")
        path = Path(path).resolve()
        version = subprocess.check_output([str(path), "-version"], text=True, timeout=10)
        bins[name] = {"sha256": digest(path), "version": version}
    return {"python": platform.python_version(), "machine": platform.machine(),
            "executables": bins,
            "packages": {name: importlib.metadata.version(name) for name in packages}}

def fingerprint(name, root=ROOT, runtime_reader=runtime):
    if name not in RECIPES:
        raise ValueError(f"unknown recipe: {name}")
    root = Path(root)
    paths, packages = RECIPES[name]
    files = {p: digest(root / p) for p in (*COMMON, *paths)}
    if name == "mux":
        fonts = sorted(p for p in (root / "assets/fonts").rglob("*") if p.is_file())
        if not fonts:
            raise ValueError("missing caption font assets")
        files.update({str(p.relative_to(root)): digest(p) for p in fonts})
    detail = {"schema": 1, "stage": name, "files": files, "runtime": runtime_reader(packages)}
    blob = json.dumps(detail, sort_keys=True, separators=(",", ":")).encode()
    return {"sha256": hashlib.sha256(blob).hexdigest(), **detail}
