"""Decode once, fan out the four original QA sampling filters over Linux pipes.

No change to thresholds, sample clock, color conversion, or blank-frame coverage.
Readers drain concurrently so one output cannot block the other outputs.
"""
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess

SPECS = (
    ("pulse", "fps=2,scale=54:96,format=gray", 54*96),
    ("motion", "fps=10,scale=54:96,format=gray", 54*96),
    ("freeze", "fps=10,scale=135:240,format=gray", 135*240),
    ("blank", "scale=108:192:flags=area,format=rgb24", 108*192*3),
)

def _read(fd):
    with os.fdopen(fd, "rb") as stream:
        return stream.read()

def decode(video, timeout=120):
    pipes = [os.pipe() for _ in SPECS]
    writes = [w for r, w in pipes]
    filters = "[0:v:0]split=4" + "".join(f"[s{i}]" for i in range(4)) + ";" + ";".join(
        f"[s{i}]{spec[1]}[v{i}]" for i, spec in enumerate(SPECS))
    args = ["ffmpeg", "-v", "error", "-i", str(video), "-filter_complex_threads", "1",
            "-filter_complex", filters]
    for i, (name, _, _) in enumerate(SPECS):
        args += ["-map", f"[v{i}]", "-an"]
        if name == "blank":
            args += ["-fps_mode", "passthrough"]
        args += ["-f", "rawvideo", f"pipe:{writes[i]}"]
    try:
        proc = subprocess.Popen(args, stderr=subprocess.PIPE, pass_fds=tuple(writes))
    except BaseException:
        for r, w in pipes:
            os.close(r)
            os.close(w)
        raise
    for w in writes:
        os.close(w)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_read, r) for r, _ in pipes]
        try:
            _, err = proc.communicate(timeout=timeout)
        except BaseException:
            proc.kill()
            proc.communicate()
            raise
        if proc.returncode:
            raise RuntimeError(f"Shared QA decode failed: {err.decode(errors='replace')[-400:]}")
        result = {}
        for (name, _, size), future in zip(SPECS, futures):
            data = future.result()
            if not data or len(data) % size:
                raise ValueError(f"Missing or partial frame data in {name}")
            result[name] = data
        return result
