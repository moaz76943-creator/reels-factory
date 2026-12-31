"""Gemini's official REST API, no spend or network call without verified free-project config."""
import base64,hashlib,json,os,re,time,urllib.request,urllib.error
from batch import sha,write
MAX_PARTS={'hook':25,'visual':25,'sound':20,'captions':15,'complete':15}
PROMPT='''Inspect the entire actual video and audio, not the project description. Give strict integer scores: hook 0–25 first two seconds, visual 0–25, sound/physical Foley 0–20, caption readability and sync 0–15, completed idea 0–15. Sev-0 includes people, faces, hands, animals, living beings, dangerous/sharp objects, astronomy, evolution, flat diagrams/arrows, baked text, music, missing male narration, unclear hook, frozen/slideshow frames, broken caption. Identify timestamps and reasons. If you cannot inspect audio or video, list that limitation as Sev-0. Output JSON only: {"parts":{"hook":0,"visual":0,"sound":0,"captions":0,"complete":0},"sev0_defects":[],"notes":[]}'''
def parse_response(response,h,elapsed):
 c=response['candidates'][0]
 if c.get('finishReason')!='STOP':raise ValueError('Gemini response incomplete')
 t=''.join(p['text'] for p in c['content']['parts'] if 'text' in p and not p.get('thought'))
 j=json.loads(t)
 s=j.get('parts',{})
 if set(s)!=set(MAX_PARTS) or any(type(s[k]) is not int or not 0<=s[k]<=v for k,v in MAX_PARTS.items()):raise ValueError('invalid rubric')
 defects=j.get('sev0_defects');notes=j.get('notes')
 if not isinstance(defects,list) or any(not isinstance(v,str) for v in defects) or not isinstance(notes,list):raise ValueError('invalid vision response')
 if not response.get('responseId') or not response.get('modelVersion'):raise ValueError('missing provider receipt')
 return {'provider':'Gemini Vision','sha256':h,'score':sum(s.values()),'parts':s,'sev0_defects':defects,'notes':notes,'verified_api_receipt':response['responseId'],'model':response['modelVersion'],'response_sha256':hashlib.sha256(json.dumps(response,sort_keys=True).encode()).hexdigest(),'elapsed_s':elapsed}
def evaluate(video,out):
 key=os.environ.get('GEMINI_API_KEY','');model=os.environ.get('GEMINI_MODEL','')
 if os.environ.get('GEMINI_FREE_PROJECT_VERIFIED')!='true' or not key or not re.fullmatch(r'gemini-[A-Za-z0-9.-]+',model):
  return {'status':'HOLD','reason':'Gemini free-project configuration not verified'}
 from pathlib import Path
 if Path(video).stat().st_size>14_000_000:return {'status':'HOLD','reason':'inline video too large; no upload/storage fallback'}
 data=Path(video).read_bytes();h=hashlib.sha256(data).hexdigest()
 payload={'contents':[{'parts':[{'inlineData':{'mimeType':'video/mp4','data':base64.b64encode(data).decode()}},{'text':PROMPT}]}],'generationConfig':{'responseMimeType':'application/json','temperature':0}}
 req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key},method='POST')
 start=time.perf_counter()
 try:
  with urllib.request.urlopen(req,timeout=120) as r:response=json.load(r)
  report=parse_response(response,h,round(time.perf_counter()-start,6))
  if sha(video)!=h:raise ValueError('video changed during Vision check')
  write(out,report);return report
 except urllib.error.HTTPError as e:return {'status':'HOLD','reason':'Gemini HTTP '+str(e.code)}
 except (OSError,ValueError,KeyError,IndexError,TypeError):return {'status':'HOLD','reason':'Gemini unavailable or response invalid'}
