"""Reject blank frames at the actual decoded frame clock (not 2 fps samples).
This is a mechanical uniform-image gate, not a composition/beauty verdict.
"""
import argparse,json,subprocess
import numpy as np
W,H=108,192
def uniform_frame(frame):
    px=frame.reshape(-1,3).astype(np.float32)
    center=np.median(px,axis=0)
    frac=float(np.mean(np.max(np.abs(px-center),axis=1)<5))
    spread=float(np.max(np.std(px,axis=0)))
    return frac>=.98 or spread<3.0,frac,spread
def inspect(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:v:0','-an','-vf',f'scale={W}:{H}:flags=area,format=rgb24','-fps_mode','passthrough','-f','rawvideo','-'])
    return inspect_bytes(raw)
def inspect_bytes(raw):
    frames=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
    if not len(frames):raise ValueError('no decoded frames')
    rejected=[]
    for i,f in enumerate(frames):
        bad,frac,spread=uniform_frame(f)
        if bad:rejected.append({'frame':i,'uniform_fraction':round(frac,5),'spatial_std':round(spread,4)})
    return {'frames':len(frames),'blank_frames':rejected,'pass':not rejected}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('video');a=p.parse_args()
    r=inspect(a.video);print(json.dumps(r));raise SystemExit(0 if r['pass'] else 1)
