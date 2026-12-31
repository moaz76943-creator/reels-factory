"""Optional Learn English Daily stage audit on decoded samples; no claims about unsampled frames.
Requires existing FFmpeg and Tesseract English model. Missing or ambiguous OCR is HOLD,
never synthesized evidence. Geometry matches Dot's stage-sticker template, not universal reels.
"""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

ORDER=['LISTEN','SEE','BUILD','YOUR TURN','USE ELSEWHERE','REMEMBER']
def clean(s):
    return ' '.join(re.findall(r'[A-Z]+',s.upper()))
def expected_samples(plan):
    stages=[];samples=[]
    for b in plan.get('beats',[]):
        stage=clean(b.get('lesson_stage',''))
        if not stages or stages[-1]!=stage:stages.append(stage)
        a,c=b['start_s'],b['end_s']
        if c<=a:raise ValueError('invalid beat times')
        samples.append((round((a+c)/2,3),stage))
    if stages!=ORDER:raise ValueError('six lesson stages missing, repeated out of order, or reversed: '+str(stages))
    return samples
def stage_crop(expected):
    # Crop to stage badge anchored at x=1030: short labels use narrower crop
    # to avoid decoding high-contrast scene objects outside the badge.
    if expected=='SEE':return 94,54,930,47
    w=max(170,min(460,round(len(expected)*21+70)))
    w+=w%2
    return w,76,1050-w,36
def phrase_ok(actual,expected):
    return (' '+clean(expected)+' ') in (' '+clean(actual)+' ')
def ocr(video,t,box,work):
    w,h,x,y=box;tmp=Path(work)/'sample.png'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-ss',str(t),'-i',str(video),'-vf',f'scale=1080:1920,crop={w}:{h}:{x}:{y},scale={w*3}:{h*3},format=gray','-frames:v','1',str(tmp)],check=True,timeout=25)
    r=subprocess.run(['tesseract',str(tmp),'stdout','-l','eng','--psm','7'],capture_output=True,text=True,timeout=20,check=True)
    return {'raw_ocr':r.stdout.strip(),'crop':list(box),'image_sha256':hashlib.sha256(tmp.read_bytes()).hexdigest()}
def audit(video,plan):
    t0=time.monotonic();samples=expected_samples(plan);rows=[]
    with tempfile.TemporaryDirectory(prefix='dot-lesson-ocr-') as work:
        for t,expected in samples:
            r=ocr(video,t,stage_crop(expected),work);r.update(time_s=t,expected=expected,pass_=clean(r['raw_ocr'])==expected);rows.append(r)
        for t,expected,box in [(samples[0][0],'LEARN ENGLISH DAILY',(410,65,40,42)),(plan['duration_s']-.7,'SUBSCRIBE FOLLOW',(830,130,125,1190))]:
            r=ocr(video,t,box,work);r.update(time_s=t,expected=expected,pass_=phrase_ok(r['raw_ocr'],expected));rows.append(r)
    return {'pass':all(r['pass_'] for r in rows),'rows':rows,'stage_samples':len(samples),'elapsed_s':round(time.monotonic()-t0,3),'scope':'OCR sampled stages using fixed Dot template crop, not complete creative/content/caption audit; ambiguity means HOLD'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('video',type=Path);p.add_argument('plan',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    try:r=audit(a.video,json.loads(a.plan.read_text()))
    except Exception as e:r={'pass':False,'error':str(e)[:600],'scope':'OCR unavailable or invalid; HOLD'}
    a.out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r));raise SystemExit(not r['pass'])
