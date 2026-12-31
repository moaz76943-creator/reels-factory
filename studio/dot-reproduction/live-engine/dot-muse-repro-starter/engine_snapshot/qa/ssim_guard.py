"""SSIM freeze-window test on decoded visual-only video, excluding captions.
Lagged windows avoid labeling a slow but visibly moving 30fps frame as frozen.
"""
import argparse,json,subprocess
import numpy as np
from scipy.ndimage import uniform_filter
WIDTH,HEIGHT,FPS=135,240,10
def ssim(a,b):
    a=a.astype(np.float32);b=b.astype(np.float32)
    ma,mb=uniform_filter(a,7),uniform_filter(b,7)
    va=uniform_filter(a*a,7)-ma*ma;vb=uniform_filter(b*b,7)-mb*mb
    cov=uniform_filter(a*b,7)-ma*mb
    return float(np.mean(((2*ma*mb+6.5025)*(2*cov+58.5225))/((ma*ma+mb*mb+6.5025)*(va+vb+58.5225))))
def analyze(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-an','-vf',f'fps={FPS},scale={WIDTH}:{HEIGHT},format=gray','-f','rawvideo','-'])
    return analyze_bytes(raw)
def analyze_bytes(raw):
    frames=np.frombuffer(raw,np.uint8).reshape(-1,HEIGHT,WIDTH)
    if len(frames)<9:raise ValueError('Too short for 0.8 second SSIM test')
    vals=[ssim(frames[i],frames[i+8]) for i in range(len(frames)-8)]
    failed=[{'start_s':round(i/FPS,2),'end_s':round((i+8)/FPS,2),'ssim':round(x,6)} for i,x in enumerate(vals) if x>.992]
    return {'windows':len(vals),'max_ssim':round(max(vals),6),'threshold':.992,'lag_s':.8,'freeze_windows':failed,'pass':not failed}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('video');args=a.parse_args()
    r=analyze(args.video);print(json.dumps(r));raise SystemExit(0 if r['pass'] else 1)
