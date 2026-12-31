"""Suggest shot-aware caption vertical regions from actual raw frames.

An advisory optical-detail/brightness heuristic only. It cannot identify
semantic importance or approve compositing. Use actual scene review before mux.
"""
from __future__ import annotations
import argparse,json,re,subprocess,time
from pathlib import Path
import numpy as np
from caption_ass import measure_factory
CENTERS=(1360,1450,1530)
W,H,FPS=270,480,5
def clock(x):
    h,m,s=x.split(':')
    return int(h)*3600+int(m)*60+float(s)
def phrases(ass):
    groups=[]
    for line in ass.splitlines():
        if not line.startswith('Dialogue:'):continue
        f=line.split(',',9)
        a,b=clock(f[1]),clock(f[2]);body=re.sub(r'\{[^}]*\}','',f[9])
        if groups and groups[-1]['body']==body and a-groups[-1]['end']<=.31:
            groups[-1]['end']=b
        else:groups.append({'start':a,'end':b,'body':body})
    if not groups:raise ValueError('ASS has no phrases')
    return groups
def decode(raw):
    result=subprocess.run(['ffmpeg','-v','error','-i',str(raw),'-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-'],check=True,capture_output=True)
    if not result.stdout or len(result.stdout)%(W*H):raise ValueError('partial decode')
    return np.frombuffer(result.stdout,dtype=np.uint8).reshape(-1,H,W)
def choices(frames,group,measure):
    lines=group['body'].split(r'\N')
    halfw=min(460,(max(map(measure,lines))+24)/2);halfh=47 if len(lines)==1 else 84
    a,b=max(0,int(group['start']*FPS)),min(len(frames),max(1,int(np.ceil(group['end']*FPS))))
    if a>=b:return None
    results=[]
    for y in CENTERS:
        x0,x1=int((540-halfw)/4),int(np.ceil((540+halfw)/4))
        y0,y1=int((y-halfh)/4),int(np.ceil((y+halfh)/4))
        if y-halfh<1280 or y+halfh>1620:continue
        patch=frames[a:b,y0:y1,x0:x1].astype(np.float32)
        if min(patch.shape)<2:continue
        edge=(np.mean(np.abs(np.diff(patch,axis=1)))+np.mean(np.abs(np.diff(patch,axis=2))))/2
        bright=np.mean(np.maximum(0,patch-125))/3
        score=edge+bright+abs(y-1450)/180
        results.append({'center_y':y,'score':round(float(score),3),'edge':round(float(edge),3),'brightness_penalty':round(float(bright),3)})
    base=next((x for x in results if x['center_y']==1450),None)
    if base is None:return None
    best=min(results,key=lambda x:x['score']);gain=base['score']-best['score']
    return {'start_s':group['start'],'end_s':group['end'],'text':group['body'].replace(r'\N',' / '),'candidates':results,
            'proposed_center_y':best['center_y'] if gain>=2.5 else 1450,'improvement_proxy':round(gain,3)}
def propose(raw,ass):
    t=time.monotonic();fs=decode(raw);measure=measure_factory();res=[choices(fs,p,measure) for p in phrases(ass)]
    return {'sampled_frames':len(fs),'seconds':round(time.monotonic()-t,3),'phrases':[x for x in res if x],
            'scope':'advisory heuristic, not semantic salience or final caption approval; review proposed position on actual frames'}
def main():
    p=argparse.ArgumentParser();p.add_argument('raw');p.add_argument('ass');p.add_argument('--out',required=True);a=p.parse_args()
    r=propose(a.raw,Path(a.ass).read_text());Path(a.out).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'phrases':len(r['phrases']),'seconds':r['seconds']}))
if __name__=='__main__':main()
