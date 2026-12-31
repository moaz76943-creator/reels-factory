"""Isolated real render entry point. No external publish API guessed or called."""
import argparse,json,re,sys
from pathlib import Path
from batch import ROOT,ID,read,write,repo_file,quarantine,sha,RULES
from evidence import Audit,release_errors
from vision_gate import evaluate
def audio_gate(audit,video):
 r=audit.run('FFmpeg','GPL-2.0-or-later',['ffmpeg','-hide_banner','-i',str(video),'-af','ebur128=peak=true,silencedetect=noise=-42dB:d=0.45','-vn','-f','null','-'])
 s=r.stderr
 vals=re.findall(r'I:\s*(-?[\d.]+) LUFS',s);peaks=re.findall(r'Peak:\s*(-?[\d.]+) dBFS',s);sil=[float(v) for v in re.findall(r'silence_duration: ([\d.]+)',s)]
 e=[]
 if r.returncode or not vals or not -14.5<=float(vals[-1])<=-13.5:e.append('LUFS gate')
 if not peaks or float(peaks[-1])>-1:e.append('true peak gate')
 if any(v>.45 for v in sil) or s.count('silence_start:')>s.count('silence_end:'):e.append('silence exceeds 0.45 s')
 return e
def main():
 p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--reel-id',required=True);p.add_argument('--out',default='out');a=p.parse_args()
 rid=a.reel_id
 if not ID.fullmatch(rid):raise ValueError('invalid reel id')
 d=Path(a.out)/rid;d.mkdir(parents=True,exist_ok=True);audit=Audit(d/'tools_manifest.json')
 try:
  r=next(x for x in read(a.manifest)['reels'] if x['reel_id']==rid)
  j=read(repo_file(r['project']));raw=d/'visual.mp4';final=d/'reel.mp4'
  voice=repo_file(j['voice']['path']);ass=d/'caption.ass'
  script=d/'script.txt';script.write_text(' '.join(x['spoken_words'] for x in j['shots']))
  cap=audit.run('FontTools','MIT',[sys.executable,str(ROOT/'engine/caption_ass.py'),'--asr',str(repo_file(j['voice']['word_times'])),'--script',str(script),'--out',str(ass),'--report',str(d/'caption-report.json')])
  if cap.returncode or sha(ass)!=r['caption_sha256']:raise ValueError('caption build/match failed')
  fonts=ROOT/'assets/fonts'
  # Require prepared TTS+physical-Foley mix with exact audited provenance, not an invented silent filler.
  if j['voice'].get('mix_verified') is not True:raise ValueError('voice/CC0 Foley mix not verified')
  # Mix was already normalized and verified; avoid a redundant loudnorm pass.
  # Reject mix failure before expensive image rendering.
  if audio_gate(audit,voice):raise ValueError('prepared dialogue/Foley audio fails mechanical gate')
  result=audit.run('Givemotion','MIT',['node',str(ROOT/'tools/givemotion/package/src/cli.js'),'render',str(repo_file(r['composition'])),'--workers','1','--gl','swiftshader','-o',str(raw.resolve())],cwd=ROOT)
  if result.returncode:raise ValueError('render failed')
  blank=audit.run('Dot Blank Frame','MIT',[sys.executable,str(ROOT/'qa/blank_frame_guard.py'),str(raw)])
  try:br=json.loads(blank.stdout)
  except ValueError:raise ValueError('blank-frame audit missing')
  write(d/'blank_frames.json',br)
  if blank.returncode or not br.get('pass'):raise ValueError('blank frame detected; preload all scene assets')
  preview=audit.run('Dot Motion Gate','MIT',[sys.executable,str(ROOT/'qa/preview_gate.py'),str(raw),'--report',str(d/'visual_motion.json')])
  if preview.returncode!=0:raise ValueError('visual motion gate failed; isolate actual footage')
  # Subtitle paths are generated safe repo paths; refuse filter syntax metacharacters.
  if any(ch in str(ass) for ch in "'[]:,;\\"):raise ValueError('unsafe subtitle path')
  x=audit.run('Dot Mux Clock','MIT',[sys.executable,'-m','engine.mux_clock',str(raw),str(voice),str(final),'--ass',str(ass),'--fonts',str(fonts)],cwd=ROOT)
  if x.returncode:raise ValueError('final mux failed or frame count changed')
  q=audit.run('Dot Review','MIT',[sys.executable,str(ROOT/'studio.py'),'review',str(repo_file(r['project'])),str(final)])
  try:report=json.loads(q.stdout)
  except ValueError:raise ValueError('invalid mechanical review')
  report['sev0_defects']=report.get('errors',[])+audio_gate(audit,final)
  report['pass']=not report['sev0_defects'];write(d/'mechanical.json',report)
  ledger=read(audit.path);ledger['video_sha256']=sha(final);write(audit.path,ledger)
  # Send only mechanically valid and adequately audited video to the user-authorized Vision service.
  from evidence import checked_tools
  vision=evaluate(final,d/'vision.json') if report['pass'] and len(checked_tools(ledger))>=RULES['min_measured_oss_tools'] else {'status':'HOLD','reason':'mechanical or 20-tool gate not passed'}
  write(d/'vision.json',vision)
  # Publisher configuration is not verified; never claim scheduling or connect arbitrary destinations.
  errors=release_errors(final,report,vision,ledger,False,False)
  if errors:quarantine(a.out,rid,errors,'release');return 2
  write(d/'ready.json',{'status':'READY_FOR_OFFICIAL_API','sha256':sha(final)});return 0
 except Exception as exc:
  quarantine(a.out,rid,[str(exc)[:300]],'render');return 2
if __name__=='__main__':sys.exit(main())
