import hashlib, json, math, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOT=ROOT/'engine_snapshot'
sys.path.insert(0,str(DOT))
from qa.review_asr import decode
from qa.hook_review_gate import phrase_end
from engine.spoken_tokens import spoken_tokens
from engine.caption_ass import build,measure_factory
from engine.audio_builder import check
def run(argv,cwd=DOT):subprocess.run(list(map(str,argv)),cwd=cwd,check=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(recipe,script,cues,out,model,runtime,resume=False):
 d=json.loads(recipe.read_text());planned=d['duration'];script_text=script.read_text()
 receipt=out/'voice-receipt.json';raw=out/'voice-raw.wav';mixed=out/'voice-mixed.wav'
 audio_inputs={'script_sha256':sha(script),'cues_sha256':sha(cues)}
 if out.exists():
  if not resume:raise ValueError('Use fresh audio job path, or --resume with exact same input and saved evidence')
  prior=json.loads((out/'audio-input-receipt.json').read_text())
  if prior!={**audio_inputs,'raw_sha256':sha(raw),'mixed_sha256':sha(mixed)}:raise ValueError('Resume audio inputs changed or corrupted')
 else:
  out.mkdir(parents=True)
  run([sys.executable,DOT/'engine/kokoro_native.py','--runtime-dir',runtime,'--script',script,'--out',raw,'--receipt',receipt])
  run([sys.executable,DOT/'engine/audio_builder.py','--voice',raw,'--cues',cues,'--out',mixed,'--work',out/'mix'])
  (out/'audio-input-receipt.json').write_text(json.dumps({**audio_inputs,'raw_sha256':sha(raw),'mixed_sha256':sha(mixed)},indent=2))
 seconds=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',mixed],text=True))
 measured=math.ceil(seconds*30-1e-7)/30
 rows=decode(mixed,model)
 (out/'asr-raw.json').write_text(json.dumps(rows,indent=2))
 (out/'measured-clock.json').write_text(json.dumps({'measured_frame_duration_s':measured,'source_duration_s':seconds,'frames':round(measured*30),'script_sha256':sha(script)},indent=2))
 # Never retime voice or hide trailing silence to fit arbitrary video timing.
 if abs(planned-measured)>.001:raise ValueError(f'Measured audio frame clock is {measured:.9f}s; adjust recipe beats to measured ASR timings then rerun --resume (no resynthesis). Preserve sound evidence.')
 if spoken_tokens(' '.join(x['word'] for x in rows))!=spoken_tokens(script_text):raise ValueError('Exact ASR mismatch; rewrite unclear pronunciation and re-synthesize')
 if any(x['end']<=x['start'] for x in rows):raise ValueError('Zero word timing; measured independent window re-decode required. Do not invent timestamps.')
 hook=phrase_end(rows,d['hook'])
 if hook is None or hook>2:raise ValueError(f'Spoken benefit incomplete by 2s: {hook}')
 aligned=[{'words':rows}]
 ass,report=build(aligned,script_text,measure_factory())
 (out/'asr-aligned.json').write_text(json.dumps(aligned,indent=2))
 (out/'captions.ass').write_text(ass)
 padded=out/'voice-padded.wav'
 run(['ffmpeg','-v','error','-i',mixed,'-af',f'apad=whole_dur={measured:.12f}','-t',f'{measured:.12f}',padded])
 audio=check(padded)
 if not audio['pass']:raise ValueError('Padded voice failed real audio gate')
 (out/'audio-ready.json').write_text(json.dumps({'status':'PREVIEW_ONLY','duration_s':measured,'caption':report,'audio':audio,'hook_end_s':hook,'publish':False},indent=2)+'\n')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('recipe',type=Path);p.add_argument('script',type=Path);p.add_argument('cues',type=Path);p.add_argument('out',type=Path);p.add_argument('--model',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
 try:prepare(a.recipe.resolve(),a.script.resolve(),a.cues.resolve(),a.out.resolve(),a.model.resolve(),a.runtime.resolve(),a.resume)
 except ValueError as e:raise SystemExit('HOLD THIS JOB ONLY: '+str(e))
