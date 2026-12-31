"""Qualitative endpoint gate for a matched-state wipe, not a visual classifier.

Inputs are actual decoded video frame and two independent *geometry-matched*
reference images, with a same-size overlay-free ROI. Never compare raw
unregistered photographs or treat this as final visual approval.
"""
from __future__ import annotations
import argparse,json,subprocess
from pathlib import Path
import numpy as np

def evaluate(actual,target,other,roi,min_separation=8.,min_advantage=3.,max_ratio=.75):
    if actual.shape!=target.shape or target.shape!=other.shape or actual.ndim!=3 or actual.shape[2]!=3:
        raise ValueError('RGB arrays must have the same geometry')
    x,y,w,h=roi
    if min(x,y)<0 or min(w,h)<16 or x+w>actual.shape[1] or y+h>actual.shape[0]:
        raise ValueError('ROI must be inside all frames')
    sl=np.s_[y:y+h,x:x+w,:]
    a,b,c=[z[sl].astype(np.float32) for z in (actual,target,other)]
    mae=lambda u,v:float(np.mean(np.abs(u-v)))
    separation=mae(b,c);target_mae=mae(a,b);other_mae=mae(a,c)
    advantage=other_mae-target_mae;ratio=target_mae/max(other_mae,1e-9)
    errors=[]
    if separation<min_separation:errors.append('REFERENCE_STATES_TOO_SIMILAR')
    if advantage<min_advantage or ratio>max_ratio:errors.append('DESTINATION_NOT_VISIBLE')
    return {'pass':not errors,'target_mae':round(target_mae,6),'other_mae':round(other_mae,6),'reference_separation':round(separation,6),'target_advantage':round(advantage,6),'target_other_ratio':round(ratio,6),'roi':list(roi),'errors':errors,'scope':'Independent geometry-matched endpoint ROI only. Human/creative and final video QA remain mandatory.'}

def read_rgb(path,width,height,frame=None):
    # Inputs must already share geometry. No resizing is silently performed.
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(path)]))
    streams=meta.get('streams',[])
    if len(streams)!=1 or (streams[0].get('width'),streams[0].get('height'))!=(width,height):raise ValueError('decoded input does not match declared geometry')
    args=['ffmpeg','-v','error','-i',str(path)]
    if frame is not None:
        if frame<0:raise ValueError('frame must be nonnegative')
        args+=['-vf',f'select=eq(n\\,{frame})']
    data=subprocess.check_output(args+['-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    if len(data)!=width*height*3:raise ValueError('incorrect decoded dimensions')
    return np.frombuffer(data,np.uint8).reshape(height,width,3)

def main():
    p=argparse.ArgumentParser();p.add_argument('--video',required=True);p.add_argument('--frame',type=int,required=True);p.add_argument('--target-ref',required=True);p.add_argument('--other-ref',required=True);p.add_argument('--width',type=int,required=True);p.add_argument('--height',type=int,required=True);p.add_argument('--roi',nargs=4,type=int,required=True);p.add_argument('--out',required=True);a=p.parse_args()
    if not 16<=a.width<=1920 or not 16<=a.height<=3840:raise ValueError('invalid frame size')
    r=evaluate(read_rgb(a.video,a.width,a.height,a.frame),read_rgb(a.target_ref,a.width,a.height),read_rgb(a.other_ref,a.width,a.height),a.roi)
    Path(a.out).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r));raise SystemExit(0 if r['pass'] else 78)
if __name__=='__main__':main()
