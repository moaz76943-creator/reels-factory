#!/usr/bin/env python3
"""Dot isolated no-network starter. Same reference motion, separately audited new recipes."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DOT=Path(os.environ.get("DOT_ENGINE_ROOT",ROOT/"engine_snapshot")).resolve()
DEPS=Path(os.environ.get("DOT_DEPS",ROOT.parent/"deps")).resolve()
RUNTIME=DOT/"tools/renderer-runtime/run.sh"
GIVE=DOT/"tools/givemotion/package/src/cli.js"
REFS={
 "oven":("oven-director-v3.html","oven_window_avoid_repeated_opening","v2","oven",806),
 "maps":("offline-director-v5.html","offline_maps_before_trip","v3","maps",780)}
ALLOWED_MOTION={"hinge","pair","focus","state","macro"}
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
 return h.hexdigest()
def command(args,log=None,cwd=ROOT,env=None):
 print("+", " ".join(map(str,args)),flush=True)
 t=time.monotonic()
 if log:
  with open(log,"wb") as f: subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 else:subprocess.run(list(map(str,args)),cwd=cwd,env=env,check=True)
 return round(time.monotonic()-t,3)
def require(p):
 if not p.is_file():raise ValueError("missing "+str(p))
 return p
def local(path):
 if not isinstance(path,str) or not re.fullmatch(r'[A-Za-z0-9_./-]+',path):raise ValueError("invalid path")
 p=(ROOT/path).resolve()
 if not p.is_relative_to(ROOT):raise ValueError("path escapes starter")
 return require(p)
def lockverify():
 lock=json.loads(require(ROOT/'LOCK.json').read_text())
 for scope,base in [('starter',ROOT),('engine',DOT)]:
  for name,h in lock[scope].items():
   if sha(require(base/name))!=h:raise ValueError('changed locked file: '+scope+'/'+name)
 if subprocess.check_output(['node','-v'],text=True).strip()!=lock['versions']['node']:raise ValueError('node version drift')
 if subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]!=lock['versions']['ffmpeg']:raise ValueError('ffmpeg version drift')
 # Match installed visual fallback for Arial used by the references.
 font_path=subprocess.check_output(['fc-match','-f','%{file}','Arial:style=Bold'],text=True).strip()
 if sha(require(Path(font_path)))!=lock['versions']['arial_bold_sha']:raise ValueError('Arial fallback font drift')
 print('LOCK PASS; pinned visual engine/tools and reference bytes match')
def render(html,out,frames=None,scale='1'):
 if out.exists():raise ValueError('output exists; choose new job id')
 out.parent.mkdir(parents=True,exist_ok=True)
 args=[RUNTIME,'node',GIVE,'render',html,'-o',out,'--fps','30','--scale',scale,'--quality','high','--workers','2','--capture','beginframe','--muted','--no-cache']
 if frames:args+=['--frames',frames]
 env={**os.environ,"DOT_CHROMIUM_ARCHIVE":os.environ.get("DOT_CHROMIUM_ARCHIVE",str(ROOT.parent/"renderer-runtime-cache/sparticuz-chromium-141.0.0.tgz"))}
 elapsed=command(args,out.with_suffix('.log'),env=env);return {'sha256':sha(out),'elapsed_seconds':elapsed}
def ref(name,job,full=False):
 lockverify()
 html,topic,ver,mix,frames=REFS[name];out=ROOT/'jobs'/job
 if out.exists():raise ValueError('job already exists')
 out.mkdir(parents=True)
 raw=out/'raw.mp4';result=render(ROOT/html,raw,None if full else '0-60')
 result.update(reference=name,frame_count=frames if full else 60,status='REFERENCE_REPRODUCTION_ONLY',publish=False)
 (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
 if full:
  w=ROOT/'projects'/topic/'work';opts=[sys.executable,DOT/'engine/review_export.py','--raw',raw,'--voice',ROOT/'evidence'/f'{mix}-mixed.wav','--ass',w/f'captions-{ver}.ass','--frames',frames,'--word-times',w/f'asr-{ver}-aligned.json','--script',w/f'script-{ver}.txt','--model',Path(os.environ.get('DOT_WHISPER_MODEL',ROOT.parent/'models/whisper-tiny-en')),'--out',out/'review']
  env={**os.environ,'PYTHONPATH':f'{DOT}:{DEPS}'}
  command(opts,out/'review-export.log',DOT,env)
 print(json.dumps(result,indent=2))
def validate(d):
 if set(d)!={'id','topic','source','hook','duration','assets','beats'}:raise ValueError('strict recipe fields required')
 if not re.fullmatch(r'[a-z0-9_]{3,60}',d['id']):raise ValueError('invalid id')
 if not d['topic'].strip() or not d['source'].startswith('https://'):raise ValueError('meaningful topic/source required')
 if not 1<=len(d['hook'].split())<=12:raise ValueError('hook <=12 words')
 if not 25<=d['duration']<=40 or not 8<=len(d['beats'])<=22:raise ValueError('duration 25–40; 8+ beats')
 for name,a in d['assets'].items():
  if set(a)!={'path','sha256','rights','review'}:raise ValueError('invalid asset contract')
  p=local(a['path'])
  if p.suffix.lower() not in ('.png','.jpg','.jpeg','.webp') or sha(p)!=a['sha256']:raise ValueError('missing or mismatched asset')
  if a['rights'] not in ('original_generated','CC0-1.0') or a['review']!='owner_rules_checked':raise ValueError('rights and visual review required')
 prev=0;events=set();result=[]
 for i,b in enumerate(d['beats']):
  m=b.get('motion')
  if m not in ALLOWED_MOTION or not {'motion','end','title','a'}<=set(b):raise ValueError('unsupported or incomplete motion beat')
  if set(b)-{'motion','end','title','a','b','tag','left','right','background','rect','pan','reverse','heat'}:raise ValueError('unrecognized beat parameter')
  if not .60<=b['end']-prev<=3.50:raise ValueError('beat pacing range .60–3.50 sec')
  if i==0 and (m not in ('hinge','state') or b['end']>2):raise ValueError('hook needs causal state motion by 2 sec')
  if not 1<=len(b['title'])<=44 or len(b.get('tag',''))>58:raise ValueError('title/tag overflow risk')
  for k in ('a','b','background'):
   if k in b and b[k] not in d['assets']:raise ValueError('unknown asset role')
  if m in ('hinge','pair','state') and ('b' not in b or b['a']==b['b']):raise ValueError('distinct second state required')
  if m=='pair' and (not b.get('left') or not b.get('right') or max(len(b['left']),len(b['right']))>24):raise ValueError('missing short pair labels')
  if m in ('hinge','focus'):
   r=b.get('rect',[])
   if len(r)!=4 or not all(type(x) is int for x in r):raise ValueError('rect must be [x,y,w,h] integers')
   x,y,w,h=r
   if not (x>=0 and y>=0 and w>=180 and h>=150 and x+w<=1080 and y+h<=1280):raise ValueError('region outside design and caption space')
  if b.get('heat') and m!='hinge':raise ValueError('heat illustration only on matched hinge')
  if abs(b.get('pan',0))>100:raise ValueError('macro pan too large')
  prev=b['end'];events.add((m,b['a'],b.get('b'),b['title']))
  result.append({**b,**{k:d['assets'][b[k]]['path'] for k in ('a','b','background') if k in b}})
 if abs(prev-d['duration'])>1e-3 or len(events)<8 or sum(b['motion']=='macro' for b in result)>len(result)/2:raise ValueError('timeline mismatch, repetition or too many camera-only beats')
 return {'beats':result}
def compile_recipe(recipe):
 lockverify();d=json.loads(local(recipe).read_text());p=validate(d)
 # Output at starter root preserves relative original asset paths; no arbitrary JS/template edits.
 target=ROOT/f"compiled-{d['id']}.html"
 html=(ROOT/'scripts/motion_library.html').read_text().replace('__DURATION__',str(d['duration'])).replace('__RECIPE__',json.dumps(p,ensure_ascii=True).replace('</','<\\/'))
 if target.exists() and target.read_text()!=html:raise ValueError('recipe id already compiled; use new id')
 target.write_text(html)
 print('COMPILED',target,'(review-only, source/motion rules checked; actual visual/audio QA still required)')
 return target
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);sub.add_parser('check')
 r=sub.add_parser('reference');r.add_argument('name',choices=REFS);r.add_argument('job');r.add_argument('--full',action='store_true')
 c=sub.add_parser('compile');c.add_argument('recipe')
 a=sub.add_parser('audition');a.add_argument('recipe');a.add_argument('job')
 args=p.parse_args()
 if hasattr(args,'job') and not re.fullmatch(r'[a-zA-Z0-9_-]{3,60}',args.job):raise ValueError('invalid job id')
 if args.cmd=='check':lockverify()
 elif args.cmd=='reference':ref(args.name,args.job,args.full)
 elif args.cmd=='compile':compile_recipe(args.recipe)
 else:
  h=compile_recipe(args.recipe);out=ROOT/'jobs'/args.job
  if out.exists():raise ValueError('job exists')
  out.mkdir()
  result=render(h,out/'hook.mp4','0-60')
  (out/'receipt.json').write_text(json.dumps({**result,'status':'SILENT_HOOK_AUDITION_NOT_FOR_DELIVERY','publish':False},indent=2)+'\n')
if __name__=='__main__':
 try:main()
 except (ValueError,FileNotFoundError,subprocess.CalledProcessError) as e:raise SystemExit('STOP THIS JOB ONLY: '+str(e))
