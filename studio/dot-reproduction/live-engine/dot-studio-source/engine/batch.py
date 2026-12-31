"""Deterministic batch validation, isolation, and immutable dispatch snapshot."""
from __future__ import annotations
import argparse,hashlib,json,re,sys,time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio import check_plan,repo_file
from qa.relevance_hook_gate import check as relevance_check
from qa.visual_story_guard import check as visual_check
RULES=json.loads((ROOT/'config/owner_rules.json').read_text())
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{2,79}$')
def read(p):return json.loads(Path(p).read_text())
def write(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 temp=p.with_suffix(p.suffix+'.tmp');temp.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n');temp.replace(p)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tokens(s):return set(re.findall(r'[a-z0-9]+',s.lower()))
def similar(a,b):
 x,y=tokens(a),tokens(b);return len(x&y)/len(x|y) if x|y else 0
def valid_slot(s):
 try:
  dt=datetime.fromisoformat(s);loc=dt.astimezone(ZoneInfo(RULES['timezone']))
  return dt.utcoffset()==loc.utcoffset() and loc.hour in RULES['schedule_hours'] and loc.minute==loc.second==loc.microsecond==0
 except (TypeError,ValueError):return False
def quarantine(out,rid,errors,stage='preflight'):
 assert ID.fullmatch(rid)
 write(Path(out)/'rejected'/rid/'report.json',{'reel_id':rid,'status':'REJECTED','stage':stage,'sev0_defects':errors})
def preflight(batch,*,channels,registry,registry_verified,root=ROOT,out=None,check_files=True):
 start=time.perf_counter()
 if batch.get('timezone')!=RULES['timezone']:raise ValueError('wrong timezone')
 reels=batch.get('reels')
 if not isinstance(reels,list) or not RULES['min_batch']<=len(reels)<=RULES['max_batch']:raise ValueError('batch must contain 5–10 items')
 approved=[];rejected=[];ids=set();topics=[];slots=set()
 for i,r in enumerate(reels):
  rid=r.get('reel_id','') if isinstance(r,dict) else ''
  safe=rid if isinstance(rid,str) and ID.fullmatch(rid) and rid not in ids else f'invalid-row-{i+1:02d}'
  e=[]
  if safe!=rid:e.append('invalid or duplicate reel ID')
  ids.add(safe)
  if not isinstance(r,dict):r={};e.append('reel object missing')
  topic=r.get('topic_id','')
  if not isinstance(topic,str) or not ID.fullmatch(topic):e.append('canonical topic missing');topic=''
  if topic and (any(similar(topic,t)>.78 for t in topics) or any(similar(topic,t)>.78 for t in registry)):e.append('topic duplicate/similarity >0.78')
  if topic:topics.append(topic)
  chan=r.get('channel_id');slot=r.get('schedule_slot_amman')
  if chan not in channels:e.append('channel not verified')
  if not valid_slot(slot):e.append('not a 12:00/20:00 Amman slot')
  target=(str(chan),str(slot))
  if target in slots:e.append('duplicate channel/slot')
  slots.add(target)
  if not registry_verified:e.append('published registry not verified')
  voice=r.get('voice_engine')
  if voice not in RULES['voice_engines']:e.append('unapproved voice engine')
  if voice=='edge_christopher' and channels.get(chan)!='Learn English Daily':e.append('edge voice restricted to Learn English Daily')
  hook=r.get('hook_first_2s',{})
  if not isinstance(hook,dict) or not 1<=len(str(hook.get('spoken','')).split())<=12 or not hook.get('visual_action'):e.append('hook missing or too long')
  try:
   p=repo_file(r['project'])
   j=read(p)
   if j.get('topic_id')!=topic:e.append('project/topic mismatch')
   if j.get('voice',{}).get('engine')!=voice:e.append('project/voice engine mismatch')
   if j.get('voice',{}).get('voice_id')!=RULES['voice_id']:e.append('owner requires exact Kokoro am_michael voice ID')
   e.extend(check_plan(j,check_files))
   visual=' '.join(str(s.get('visual',''))+' '+str(s.get('hero_action','')) for s in j.get('shots',[]))
   banned=sorted(tokens(visual)&set(RULES['forbidden_visual_terms']))
   if banned:e.append('forbidden visual terms: '+','.join(banned))
   if j.get('music') is not False:e.append('explicit zero-music declaration required')
   if not j.get('foley') or any(a.get('license')!='CC0' for a in j['foley']):e.append('documented physical CC0 Foley required')
   if check_files:
    editorial_path=repo_file(j['editorial_plan'])
    editorial=read(editorial_path)
    if sha(editorial_path)!=r.get('editorial_sha256'):e.append('editorial plan SHA mismatch')
    e.extend(relevance_check(editorial)['errors'])
    e.extend(visual_check(editorial)['errors'])
    choice=next((h for h in editorial.get('hooks',[]) if h.get('id')==editorial.get('selected_hook')), {})
    if choice.get('line')!=hook.get('spoken'):e.append('dispatch hook differs from selected editorial hook')
    v=j.get('voice',{});receipt=read(repo_file(v['tts_receipt']))
    if receipt.get('engine')!='kokoro_am_michael' or receipt.get('voice_id')!=RULES['voice_id'] or receipt.get('mixed_audio_sha256')!=sha(repo_file(v['path'])):e.append('exact voice synthesis receipt and audio SHA missing or mismatched')
    for a in j.get('foley',[]):
     if sha(repo_file(a['path']))!=a['sha256']:e.append('Foley SHA mismatch')
    for field in ['composition','caption_ass']:
     path=repo_file(r[field])
     if not path.is_file():e.append(field+' missing')
    if not r.get('composition_sha256') or sha(repo_file(r['composition']))!=r['composition_sha256']:e.append('composition SHA mismatch')
    if not r.get('caption_sha256') or sha(repo_file(r['caption_ass']))!=r['caption_sha256']:e.append('caption SHA mismatch')
  except (OSError,KeyError,ValueError,TypeError):e.append('project, rights, composition or captions missing/invalid')
  if e:
   rejected.append({'reel_id':safe,'errors':e})
   if out:quarantine(out,safe,e)
  else:approved.append(r)
 return {'batch_id':batch.get('batch_id'),'timezone':RULES['timezone'],'reels':approved,'rejected':rejected,'elapsed_s':round(time.perf_counter()-start,6)}
def main():
 a=argparse.ArgumentParser();a.add_argument('--in',dest='manifest',required=True);a.add_argument('--out',required=True);a.add_argument('--report-dir',required=True);args=a.parse_args()
 ch=read(ROOT/'config/channels.json');reg=read(ROOT/'state/registry_status.json')
 registry=[json.loads(x)['topic_id'] for x in (ROOT/'state/published_registry.jsonl').read_text().splitlines() if x.strip()]
 approved=preflight(read(args.manifest),channels={x['id']:x['name'] for x in ch['channels']} if ch['status']=='verified' else {},registry=registry,registry_verified=reg['status']=='verified',out=args.report_dir)
 write(args.out,approved);print(json.dumps(approved))
if __name__=='__main__':main()
