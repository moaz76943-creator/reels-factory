"""Verified exact Kokoro voice, from pinned local ggml-org release and model files.
No ONNX, no provider service, no network/download arguments. Fail closed.
"""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
from batch import ROOT,sha,write
from caption_ass import preflight_script_width
def verify(root,config):
 root=Path(root).resolve()
 paths=[root/config[k] for k in ['runtime_executable','model','projector']]
 for p,k in zip(paths,['runtime_executable_sha256','model_sha256','projector_sha256']):
  if not p.is_file() or sha(p)!=config[k]:raise ValueError('Pinned runtime or model verification failed: '+p.name)
 return paths
def synth(root,script,output,receipt,config):
 script=Path(script).resolve();output=Path(output).resolve()
 if output.exists():raise ValueError('Use a fresh filename or reuse verified cache')
 text=script.read_text().strip()
 if not text:raise ValueError('Script missing')
 too_wide=preflight_script_width(text)
 if too_wide:raise ValueError('Script word exceeds 94px caption bound before TTS: '+json.dumps(too_wide))
 exe,model,projector=verify(root,config)
 started=time.monotonic()
 env={k:v for k,v in os.environ.items() if k not in ['LD_PRELOAD','LD_LIBRARY_PATH']}
 command=[str(exe),'-m',str(model),'-mm',str(projector),'-p',text,'--tts-voice','am_michael','--tts-lang','en-us','--output',str(output)]
 p=subprocess.run(command,env=env,capture_output=True,text=True,timeout=240,check=True)
 if not output.is_file() or output.stat().st_size<=44:raise ValueError('No valid synthesized audio')
 r={'engine':'kokoro_am_michael','voice_id':'am_michael','script_sha256':sha(script),'raw_audio_sha256':sha(output),'runtime_sha256':sha(exe),'model_sha256':sha(model),'projector_sha256':sha(projector),'elapsed_s':round(time.monotonic()-started,3),'native_rate':True,'local_only':True,'runtime_log_sha256':hashlib.sha256((p.stdout+p.stderr).encode()).hexdigest()}
 write(receipt,r);return r
def main():
 p=argparse.ArgumentParser();p.add_argument('--runtime-dir',required=True);p.add_argument('--script',required=True);p.add_argument('--out',required=True);p.add_argument('--receipt',required=True);a=p.parse_args()
 cfg=json.loads((ROOT/'config/kokoro_native.json').read_text())
 print(json.dumps(synth(a.runtime_dir,a.script,a.out,a.receipt,cfg)))
if __name__=='__main__':main()
