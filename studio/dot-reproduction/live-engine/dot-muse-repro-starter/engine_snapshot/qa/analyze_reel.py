#!/usr/bin/env python3
"""Measured Reel analysis: motion per 0.5s, static segments, cuts, audio presence.
Stdlib + ffmpeg/ffprobe only. Read-only: never modifies the input."""
import argparse, json, subprocess, sys

def probe(path):
    out = subprocess.run(["ffprobe","-v","error","-show_entries",
        "format=duration:stream=codec_type,width,height,r_frame_rate",
        "-of","json",path],capture_output=True,text=True)
    if out.returncode: raise SystemExit(f"ffprobe failed: {out.stderr.strip()[:300]}")
    d=json.loads(out.stdout); streams=d.get("streams",[])
    v=next((s for s in streams if s["codec_type"]=="video"),{})
    return {"duration_s":round(float(d["format"]["duration"]),2),
            "width":v.get("width"),"height":v.get("height"),
            "has_audio":any(s["codec_type"]=="audio" for s in streams)}

def motion_series(path, fps=2, w=54, h=96):
    """Mean absolute frame difference (0-255) between consecutive sampled frames."""
    p=subprocess.run(["ffmpeg","-v","error","-i",path,"-vf",f"fps={fps},scale={w}:{h},format=gray",
                      "-f","rawvideo","-"],capture_output=True)
    if p.returncode: raise SystemExit("ffmpeg frame extraction failed")
    size=w*h; frames=[p.stdout[i:i+size] for i in range(0,len(p.stdout)-size+1,size)]
    return [round(sum(abs(a-b) for a,b in zip(frames[i],frames[i-1]))/size,2)
            for i in range(1,len(frames))]

def analyze(path, static_threshold=1.0):
    info=probe(path); m=motion_series(path)
    static=[]; start=None
    for i,val in enumerate(m+[999]):
        if val<static_threshold and start is None: start=i
        if val>=static_threshold and start is not None:
            static.append({"from_s":round(start*0.5,1),"to_s":round(i*0.5,1),
                           "length_s":round((i-start)*0.5,1)}); start=None
    cuts=[round((i+1)*0.5,1) for i,v in enumerate(m) if v>25]
    hook=m[:6]
    red=[]
    if info["duration_s"]<25: red.append("duration_below_25s")
    if any(s["length_s"]>2.5 for s in static): red.append("static_segment_over_2.5s")
    if not info["has_audio"]: red.append("no_audio_stream")
    if hook and max(hook)<static_threshold: red.append("no_motion_in_first_3s")
    return {**info,"motion_per_0.5s":m,"static_segments":static,"hard_cuts_at_s":cuts,
            "hook_motion_first_3s":hook,"red_lines":red,
            "unknowns":["music_presence","beauty","idea_clarity","pronunciation"]}

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("video"); a=ap.parse_args()
    print(json.dumps(analyze(a.video),ensure_ascii=False,indent=1))
