import argparse,itertools,json,subprocess,time,hashlib
from pathlib import Path
import numpy as np
import scipy
from scipy.fft import dctn
from qa.repeated_composition_advisory import rank
parser=argparse.ArgumentParser()
parser.add_argument('--cuts',required=True)
parser.add_argument('videos',nargs='+',type=Path)
args=parser.parse_args()
cuts=json.loads(args.cuts)
def dct_rank(raw):
    f=np.frombuffer(raw,np.uint8).reshape(-1,96,54)
    indices=[[min(len(f)-1,round((a+(b-a)*q)*10)) for q in (.35,.65,.85)] for a,b in zip(cuts,cuts[1:])]
    hashes={}
    for i in set(itertools.chain.from_iterable(indices)):
        ac=dctn(f[i].astype(np.float32),type=2,norm='ortho')[:8,:8].ravel()[1:]
        hashes[i]=ac>np.median(ac)
    pairs=[]
    for i,j in itertools.combinations(range(len(indices)),2):
        if j-i<2:continue
        sims=[(float(np.mean(hashes[a]==hashes[b])),a,b) for a in indices[i] for b in indices[j]]
        hit,a,b=max(sims)
        pairs.append({'shot_pair':[i+1,j+1],'similarity':round(hit,4),'median':round(float(np.median([v[0] for v in sims])),4),'times':[a/10,b/10]})
    return sorted(pairs,key=lambda p:(p['similarity'],p['median']),reverse=True)[:5]
result={'tool':'SciPy dctn','version':scipy.__version__,'method':'independent low-frequency luminance fingerprint; not ImageHash package','same_samples':True,'inputs':{}}
for p in args.videos:
 v=p.stem
 raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-an','-vf','fps=10,scale=54:96,format=gray','-f','rawvideo','-'])
 t=time.monotonic();s=rank(raw,cuts);st=time.monotonic()-t
 t=time.monotonic();d=dct_rank(raw);dt=time.monotonic()-t
 result['inputs'][v]={'SHA256':hashlib.sha256(p.read_bytes()).hexdigest(),'SSIM_s':round(st,4),'DCT_s':round(dt,4),'SSIM':s['ranked_pairs'],'DCT':d}
print(json.dumps(result,indent=2))
