"""Pre-render foreground contrast on an explicitly text-free source crop.
Advisory only: does not measure animated final glyph outlines, compression or formal WCAG compliance.
Normalized box in source coordinates; caller must account for scene transforms.
"""
import argparse
import json
import time
from pathlib import Path
import subprocess
import numpy as np

def luminance(rgb):
    x=np.asarray(rgb,dtype=np.float64)/255.
    linear=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
    return linear@np.array([.2126,.7152,.0722])

def evaluate(rgb, box, threshold=4.5):
    x0,y0,x1,y1=box
    if not (0<=x0<x1<=1 and 0<=y0<y1<=1):
        raise ValueError("Box must be normalized and nonempty")
    if rgb.ndim!=3 or rgb.shape[2]!=3:
        raise ValueError("Expected RGB image")
    h,w=rgb.shape[:2]
    crop=rgb[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
    if not crop.size:raise ValueError("Empty crop")
    l=luminance(crop)
    out={}
    for name,fg in [('white',1.),('black',0.)]:
        ratio=(np.maximum(l,fg)+.05)/(np.minimum(l,fg)+.05)
        out[name]={'p10':round(float(np.quantile(ratio,.1)),3),
                   'median':round(float(np.median(ratio)),3),
                   'fraction_at_threshold':round(float(np.mean(ratio>=threshold)),4)}
    best=max(out,key=lambda n:out[n]['p10'])
    recommendation=best if out[best]['p10']>=threshold else 'dual-outline-or-reposition'
    return {'scope':'text-free source crop advisory; verify the actual final overlay and every moving state',
            'threshold':threshold,'normalized_box':list(box),'pixels':int(l.size),
            'options':out,'recommendation':recommendation}
def main():
    p=argparse.ArgumentParser();p.add_argument('image');p.add_argument('--box',nargs=4,type=float,required=True);p.add_argument('--out')
    a=p.parse_args();t=time.monotonic();raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",a.image,"-vf","scale=540:960,format=rgb24","-frames:v","1","-f","rawvideo","-"])
    if len(raw)!=540*960*3:raise ValueError('Unable to decode image')
    r=evaluate(np.frombuffer(raw,np.uint8).reshape(960,540,3),a.box);r['image']=str(Path(a.image).name);r['elapsed_s']=round(time.monotonic()-t,3)
    s=json.dumps(r,indent=2)
    if a.out:Path(a.out).write_text(s+'\n')
    print(s)
if __name__=='__main__':main()
