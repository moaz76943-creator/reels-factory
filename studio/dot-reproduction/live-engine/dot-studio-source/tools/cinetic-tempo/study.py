"""Minimal MIT-licensed extraction from Cinetic Studio study.py.
Original by Leonxlnx; see LICENSE.txt. Only operations needed by tempo.py.
"""
import json
import subprocess as sp
from fractions import Fraction
import numpy as np

def metadata(path, *, start=False):
    raw = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts,duration,flags:stream=width,height,time_base:stream_side_data=rotation",
            "-of",
            "json",
            str(path),
        ]
    )
    m = json.loads(raw)
    if not m.get("streams") or not m.get("packets"):
        raise ValueError("Provide a local movie with a readable picture track.")
    st = m["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    if any(int(r.get("rotation", 0)) % 180 for r in st.get("side_data_list", [])):
        w, h = h, w
    # A stream-copy trim can retain an earlier keyframe and its dependencies.
    # FFmpeg decodes that preroll but never presents packets flagged discard.
    packets = [p for p in m["packets"] if "D" not in p.get("flags", "")]
    if not all("pts" in p for p in packets):
        raise ValueError("This video needs presentation timestamps on each picture.")
    # Keep whole stream ticks until the origin has been subtracted. Subtracting
    # already rounded seconds can move a trimmed 60 Hz take one picture early.
    unit = float(Fraction(st["time_base"]))
    ticks = np.sort(np.array([int(p["pts"]) for p in packets], dtype=np.int64))
    if len(ticks) < 2 or unit <= 0 or np.any(np.diff(ticks) <= 0):
        raise ValueError("Need distinct ordered timestamps for at least two frames.")
    last = max(packets, key=lambda p: int(p["pts"]))
    tail = int(last.get("duration") or 0) or float(np.median(np.diff(ticks)))
    times = (ticks - ticks[0]) * unit
    result = ((w, h), times, float(times[-1] + tail * unit))
    return (*result, float(ticks[0] * unit)) if start else result

def read(path, size):
    """Stream in presentation order. Never store the full frame sequence."""
    w, h = size
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        f"scale={w}:{h}:flags=area,format=bgr24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        try:
            while True:
                buf = p.stdout.read(w * h * 3)
                if not buf:
                    break
                if len(buf) != w * h * 3:
                    raise ValueError("Unexpected partial decoded frame.")
                yield np.frombuffer(buf, np.uint8).reshape((h, w, 3))
            if p.wait():
                raise RuntimeError("FFmpeg could not decode the full video.")
        finally:
            if p.poll() is None:
                p.kill()

def _nearest(times, t):
    j = int(np.searchsorted(times, t))
    if j == 0 or j == len(times):
        return min(j, len(times) - 1)
    return j - 1 if t - times[j - 1] <= times[j] - t else j
