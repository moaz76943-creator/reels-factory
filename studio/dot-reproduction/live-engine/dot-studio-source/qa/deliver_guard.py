#!/usr/bin/env python3
"""Final-file delivery guard (ours, MIT, stdlib+ffprobe only).

Capability 5 of a million-view Reel: retention measurement is worthless
if the platform crushes, rotates or rejects the file before anyone sees
it. Pixel guards (motion/transition/hook) never look at the container.
This checks the delivery spec of the finished Reel file: h264/yuv420p
(444/422/10-bit breaks players), constant frame rate (VFR desyncs
captions and platform trims), no rotation metadata (plays sideways in
some editors), no HDR/BT.2020 tags (washed-out SDR conversion), AAC
audio at >=32kHz, sane video bitrate for 1080x1920 (a starved master
gets crushed again by platform re-encode), faststart moov (warning).
It cannot judge content, beauty or retention; that stays human/peer.

Usage: python3 deliver_guard.py reel.mp4 [reel2.mp4 ...]
Exit 1 when any defect is found.
"""
import argparse, json, struct, subprocess, sys

def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams",
                        "-show_format", "-of", "json", path],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}

def moov_before_mdat(path):
    """True/False from top-level box order; None if unreadable/not mp4."""
    try:
        with open(path, "rb") as f:
            while True:
                head = f.read(8)
                if len(head) < 8:
                    return None
                size, box = struct.unpack(">I4s", head)
                if box == b"moov":
                    return True
                if box == b"mdat":
                    return False
                if size == 1:
                    size = struct.unpack(">Q", f.read(8))[0]
                    f.seek(size - 16, 1)
                elif size == 0:
                    return None
                else:
                    f.seek(size - 8, 1)
    except OSError:
        return None

def rate(s):
    try:
        n, d = str(s).split("/")
        return float(n) / float(d) if float(d) else 0.0
    except Exception:
        return 0.0

def check_one(path):
    defects, warnings = [], []
    info = probe(path)
    streams = info.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    if not video:
        return {"path": path, "ok": False,
                "defects": [f"{path}: no readable video stream"],
                "warnings": []}
    fmt = info.get("format", {}).get("format_name", "")
    if "mp4" not in fmt and "mov" not in fmt:
        defects.append(f"container {fmt} is not mp4/mov -- platforms "
                       "re-wrap or reject; deliver mp4")
    codec = video.get("codec_name", "?")
    if codec != "h264":
        defects.append(f"video codec {codec} != h264 -- widest platform "
                       "support is h264; re-encode the master")
    pix = video.get("pix_fmt", "?")
    if pix not in ("yuv420p", "yuvj420p"):
        defects.append(f"pixel format {pix} != yuv420p -- 444/422/10-bit "
                       "breaks players and platform ingest")
    for sd in video.get("side_data_list", []):
        rot = sd.get("rotation")
        if rot:
            defects.append(f"rotation metadata {rot}deg -- file plays "
                           "sideways in editors that ignore it; bake "
                           "rotation into pixels")
    if video.get("tags", {}).get("rotate") not in (None, "0"):
        defects.append("legacy rotate tag present -- bake rotation "
                       "into pixels")
    transfer = video.get("color_transfer", "")
    primaries = video.get("color_primaries", "")
    if transfer in ("smpte2084", "arib-std-b67") or primaries == "bt2020":
        defects.append(f"HDR/BT.2020 tags ({primaries}/{transfer}) -- "
                       "SDR platforms wash it out; deliver bt709 SDR")
    avg, real = rate(video.get("avg_frame_rate")), rate(video.get("r_frame_rate"))
    if avg and real and abs(avg - real) / real > 0.02:
        defects.append(f"variable frame rate (avg {avg:.2f} vs nominal "
                       f"{real:.2f}fps) -- desyncs captions/trims; "
                       "render CFR")
    w, h = int(video.get("width", 0)), int(video.get("height", 0))
    vbr = int(video.get("bit_rate", 0) or 0)
    if w >= 1000 and vbr and vbr < 1_500_000:
        defects.append(f"video bitrate {vbr/1e6:.2f}Mbps starved for "
                       f"{w}x{h} -- platform re-encode will crush it; "
                       "master >=4Mbps")
    if not audio:
        warnings.append("no audio stream -- silent Reel (voice/SFX lost?)")
    for a in audio:
        ac = a.get("codec_name", "?")
        if ac not in ("aac", "mp3"):
            defects.append(f"audio codec {ac} != aac -- platform ingest "
                           "risk; deliver AAC")
        sr = int(a.get("sample_rate", 0) or 0)
        if sr and sr < 32000:
            defects.append(f"audio sample rate {sr}Hz < 32000 -- voice "
                           "sounds telephone-thin")
        if int(a.get("channels", 0) or 0) > 2:
            defects.append("audio >2 channels -- downmix to stereo/mono")
    fast = moov_before_mdat(path)
    if fast is False:
        warnings.append("moov after mdat (no faststart) -- slow start "
                        "on upload/preview; add -movflags +faststart")
    return {"path": path, "ok": not defects, "defects": defects,
            "warnings": warnings,
            "spec": {"codec": codec, "pix_fmt": pix, "fps_avg": round(avg, 2),
                     "fps_nominal": round(real, 2),
                     "video_mbps": round(vbr / 1e6, 2) if vbr else None,
                     "faststart": fast}}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    a = ap.parse_args()
    results = [check_one(v) for v in a.videos]
    print(json.dumps(results, ensure_ascii=False, indent=1))
    sys.exit(1 if any(not r["ok"] for r in results) else 0)

if __name__ == "__main__":
    main()
