"""Scoped studio-background hook check. Estimates foreground occupancy from
similar corner colors; not a generic object detector for photographs."""
import argparse,json,subprocess
import numpy as np
W,H=108,192
def measure(frame):
    corners=np.concatenate([frame[:8,:8].reshape(-1,3),frame[:8,-8:].reshape(-1,3),frame[-8:,:8].reshape(-1,3),frame[-8:,-8:].reshape(-1,3)])
    center=np.median(corners,axis=0)
    if np.max(np.std(corners.astype(float),axis=0))>18:
        return {"applicable":False,"reason":"corners not uniform; use manual photo review"}
    mask=np.max(abs(frame.astype(float)-center),axis=2)>28
    y,x=np.nonzero(mask)
    if not len(y):return {"applicable":True,"pass":False,"area":0,"width":0,"height":0}
    area=float(mask.mean());w=float((x.max()-x.min()+1)/W);h=float((y.max()-y.min()+1)/H)
    return {"applicable":True,"area":round(area,4),"width":round(w,4),"height":round(h,4),"pass":area>=.10 and w>=.5 and h>=.45}
def inspect(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',path,'-an','-vf',f'fps=4,scale={W}:{H}:flags=area,format=rgb24','-f','rawvideo','-'])
    frames=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
    rows=[dict(t=i/4,**measure(x)) for i,x in enumerate(frames[:8])]
    applied=[x for x in rows if x['applicable']]
    return {'applicable_frames':len(applied),'frames':rows,'pass':len(applied)>=4 and all(x.get('pass') for x in applied),'scope':'neutral-background studio hook only; visual semantics and framing manually inspected'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('video');a=p.parse_args();r=inspect(a.video);print(json.dumps(r));raise SystemExit(0 if r['pass'] else 1)
