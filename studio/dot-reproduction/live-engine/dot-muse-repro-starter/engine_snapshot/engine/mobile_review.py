"""Create an Android-friendly review copy without changing the production master."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

MAX_BYTES = 4_850_000  # conservative <5 MiB chat delivery limit
AUDIO_KBPS = 128

def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=size,duration:stream=codec_name,codec_type,width,height",
        "-of", "json", str(path)
    ], text=True))

def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def video_kbps(seconds, max_bytes=MAX_BYTES):
    if seconds <= 0 or max_bytes <= 0:
        raise ValueError("positive duration and size required")
    # AAC plus mux overhead and VBR variability; remaining budget for video.
    return max(150, min(1800, int(max_bytes * .93 * 8 / seconds / 1000) - AUDIO_KBPS))

def build(source, target):
    source = Path(source).resolve()
    target = Path(target).resolve()
    if source == target:
        raise ValueError("never overwrite source/master")
    meta = probe(source)
    duration = float(meta["format"]["duration"])
    sha = digest(source)
    if not any(s["codec_type"] == "audio" for s in meta["streams"]):
        raise ValueError("voiced reel required")
    picture = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    if not picture or picture["width"] * 16 != picture["height"] * 9:
        raise ValueError("master must be portrait 9:16")
    if target.exists():
        raise FileExistsError("review copy exists; choose a new path")
    kbps = video_kbps(duration)
    temp = target.with_suffix(".partial.mp4")
    try:
        for attempt in range(3):
            cmd = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
                "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "fast",
                "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps*1.15)}k",
                "-bufsize", f"{int(kbps*1.7)}k", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k", "-ar", "48000",
                "-movflags", "+faststart", str(temp)
            ]
            subprocess.run(cmd, check=True)
            size = temp.stat().st_size
            if size <= MAX_BYTES:
                data = probe(temp)
                if abs(float(data["format"]["duration"]) - duration) > .08:
                    raise ValueError("review duration changed")
                if not any(s["codec_name"] == "aac" for s in data["streams"]):
                    raise ValueError("audio missing")
                subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(temp),
                                "-f", "null", "-"], check=True)
                if digest(source) != sha:
                    raise ValueError("source changed")
                temp.replace(target)
                receipt = {"source_sha256": sha, "review_sha256": digest(target),
                           "size_bytes": size, "duration_s": duration, "review_only": True,
                           "width": 720, "height": 1280, "video_kbps": kbps}
                target.with_suffix(".receipt.json").write_text(json.dumps(receipt, indent=2))
                return receipt
            kbps = max(150, int(kbps * MAX_BYTES / size * .9))
        raise ValueError("cannot meet mobile size budget")
    finally:
        if temp.exists():
            temp.unlink()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("target")
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.target)))
