"""Measure actual rendered ASS pixels, not layout estimates. No video edits."""
from __future__ import annotations
import argparse,json,os,subprocess,tempfile,time
from pathlib import Path
import numpy as np
W,H=1080,1920
SAFE=(80,1000,1280,1620)
def bounds(frame, threshold=10):
    y,x=np.nonzero(frame>threshold)
    return None if not x.size else [int(x.min()),int(x.max()),int(y.min()),int(y.max())]
def evaluate(boxes,total,expected):
    active=[b for b in boxes if b is not None]
    bad=[{'frame':i,'bbox':b} for i,b in enumerate(boxes) if b and not(SAFE[0]<=b[0]<=b[1]<=SAFE[1] and SAFE[2]<=b[2]<=b[3]<=SAFE[3])]
    bbox=[min(b[0] for b in active),max(b[1] for b in active),min(b[2] for b in active),max(b[3] for b in active)] if active else None
    return {'pass':total==expected and len(boxes)==total and bool(active) and not bad,'frames':total,'expected_frames':expected,'active':len(active),'bbox':bbox,'violations':bad}
def audit(ass,fonts,frames,fps=30):
    ass,fonts=Path(ass).resolve(),Path(fonts).resolve()
    if not ass.is_file() or not fonts.is_dir() or frames<1 or fps<1:raise ValueError('bad inputs')
    # Restrict filter-path punctuation instead of interpolating untrusted escapes.
    if any(c in str(ass)+str(fonts) for c in "'\\:[],;\n"):raise ValueError('unsupported filter path')
    start=time.monotonic();boxes=[]
    with tempfile.TemporaryDirectory(prefix='dot-caption-fontcache-') as cache:
        env=dict(os.environ,XDG_CACHE_HOME=cache)
        cmd=['ffmpeg','-nostdin','-v','error','-f','lavfi','-i',f'color=c=black:s={W}x{H}:r={fps}','-vf',f'ass={ass}:fontsdir={fonts},format=gray','-frames:v',str(frames),'-f','rawvideo','-']
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env) as p:
            while len(boxes)<frames:
                data=p.stdout.read(W*H)
                if len(data)!=W*H:break
                boxes.append(bounds(np.frombuffer(data,np.uint8).reshape(H,W)))
            code=p.wait()
    r=evaluate(boxes,len(boxes),frames);r['pass']=r['pass'] and code==0;r.update(fps=fps,elapsed_s=round(time.monotonic()-start,3),scope='Visible caption pixels rendered against black; no creative overlap or final AAC claim. Full cadence iff fps matches native.')
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--ass',required=True);p.add_argument('--fonts',required=True);p.add_argument('--frames',type=int,required=True);p.add_argument('--fps',type=int,default=30);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    r=audit(a.ass,a.fonts,a.frames,a.fps);a.out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r));raise SystemExit(not r['pass'])
