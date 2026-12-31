"""Four decoded frames around each planned cut; no visual approval inferred."""
import argparse,json,subprocess
from pathlib import Path
from fractions import Fraction

def transitions(beats,fps,frames):
    if fps<=0 or frames<=0:raise ValueError("invalid frame clock")
    out=[]
    for beat in beats[1:]:
        cut=round(float(beat['start_s'])*fps)
        if cut<1 or cut>=frames:raise ValueError("cut outside decoded timeline")
        d=max(1,round(fps*.1))
        indices=[max(0,cut-d),cut-1,cut,min(frames-1,cut+d)]
        out.append({"time":beat['start_s'],"indices":indices,"beat":beat["composition_id"]})
    return out

def create(video,plan,out):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=r_frame_rate,nb_frames','-of','json',str(video)],text=True))['streams'][0]
    fps=float(Fraction(info['r_frame_rate']));frames=int(info['nb_frames'])
    rows=transitions(plan['beats'],fps,frames);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    records=[]
    for i in range(0,len(rows),3):
        group=rows[i:i+3]
        idx=[n for row in group for n in row['indices']]
        if len(set(idx))!=len(idx):raise ValueError("duplicate frame probes; beats too close")
        select='+'.join(f'eq(n\\,{n})' for n in idx)
        vf=f'select={select},scale=180:320,tile=4x{len(group)}'
        path=out/f'transitions-{i//3+1:02d}.jpg'
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),'-vf',vf,'-frames:v','1',str(path)],check=True)
        if not path.is_file():raise ValueError('transition sheet missing')
        records.append({'sheet':str(path),'rows':group})
    report={'frames':frames,'fps':fps,'sheets':records,'scope':'manual visual review, not pass score'}
    (out/'manifest.json').write_text(json.dumps(report,indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('video');p.add_argument('plan');p.add_argument('out');a=p.parse_args()
    print(json.dumps(create(a.video,json.loads(Path(a.plan).read_text()),a.out)))
