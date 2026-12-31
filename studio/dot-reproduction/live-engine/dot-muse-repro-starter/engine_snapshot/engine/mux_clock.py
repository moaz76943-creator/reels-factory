"""Mux final video while preserving every frame; pad tiny audio end drift.
No -shortest: it can drop a complete final video frame."""
import argparse
import fractions
import json
import os
import subprocess
import tempfile
from pathlib import Path
from engine.segment_repair import spec

def mux_clock(video,audio,out,ass=None,fonts=None):
    video,audio,out=map(Path,(video,audio,out))
    if out.exists():raise ValueError("refuse overwrite")
    info,count=spec(video)
    fps=fractions.Fraction(info['r_frame_rate'])
    if fps!=30:raise ValueError("expected 30 fps")
    duration=count/fps
    args=['ffmpeg','-v','error','-i',str(video),'-i',str(audio),'-map','0:v:0','-map','1:a:0']
    if ass is not None:
        if not fonts:raise ValueError("fonts required with captions")
        args+=['-vf',f'ass={ass}:fontsdir={fonts}']
    args+=['-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-af',f'apad=whole_dur={float(duration):.9f}',
           '-frames:v',str(count),'-t',f'{float(duration):.9f}','-c:a','aac','-ar','48000','-b:a','192k','-movflags','+faststart',str(out)]
    if ass is not None:
        # Fontconfig may lack writable HOME/XDG cache on locked runners.
        # Isolate the cache to this caption render; do not alter fonts, HOME or system configuration.
        with tempfile.TemporaryDirectory(prefix="dot-fontconfig-") as cache:
            env={**os.environ,"XDG_CACHE_HOME":cache}
            subprocess.run(args,check=True,env=env)
    else:
        subprocess.run(args,check=True)
    actual,n=spec(out)
    if n!=count or actual!=info:raise ValueError(f"mux frame count/spec mismatch: {count}->{n}")
    return {'pass':True,'source_frames':count,'output_frames':n,'duration_s':float(duration),'clock':'exact frames with bounded audio padding'}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('video');p.add_argument('audio');p.add_argument('output');p.add_argument('--ass');p.add_argument('--fonts');a=p.parse_args()
    print(json.dumps(mux_clock(a.video,a.audio,a.output,a.ass,a.fonts)))
