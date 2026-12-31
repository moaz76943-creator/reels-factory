"""Evidence bound to exact video bytes; missing evidence blocks official scheduling."""
from pathlib import Path
import hashlib,json,time,subprocess
from batch import RULES,write,sha
ALLOWED={'MIT','Apache-2.0','BSD-2-Clause','BSD-3-Clause','ISC','OFL-1.1','LGPL-2.1-or-later','GPL-2.0-or-later','GPL-3.0-or-later','CC0-1.0'}
class Audit:
 def __init__(self,path):self.path=Path(path);self.rows=[]
 def run(self,tool,license,argv,*,cwd=None,timeout=1800):
  start=time.perf_counter()
  r=subprocess.run(argv,cwd=cwd,capture_output=True,text=True,timeout=timeout)
  self.rows.append({'tool':tool,'license':license,'elapsed_s':round(time.perf_counter()-start,6),'exit_code':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest(),'executed':True})
  write(self.path,{'tools':self.rows})
  return r
def checked_tools(audit):
 return {x['tool'] for x in audit.get('tools',[]) if x.get('executed') is True and x.get('exit_code')==0 and x.get('license') in ALLOWED and isinstance(x.get('elapsed_s'),(float,int)) and x['elapsed_s']>0 and all(len(x.get(k,''))==64 for k in ['stdout_sha256','stderr_sha256'])}
def release_errors(video,mechanical,vision,audit,registry_verified,channel_verified):
 h=sha(video);errors=[]
 if mechanical.get('pass') is not True or mechanical.get('sha256')!=h:errors.append('mechanical gate not passed on exact output')
 if mechanical.get('sev0_defects')!=[]:errors.append('mechanical Sev-0 present or unknown')
 if vision.get('provider')!='Gemini Vision' or vision.get('sha256')!=h or vision.get('sev0_defects')!=[] or not isinstance(vision.get('score'),(int,float)) or not RULES['vision_score_min']<=vision['score']<=100 or not vision.get('verified_api_receipt'):errors.append('missing genuine Gemini Vision approval for exact output')
 if audit.get('video_sha256')!=h or len(checked_tools(audit))<RULES['min_measured_oss_tools']:errors.append('fewer than 20 measured licensed tools on exact output')
 if not registry_verified:errors.append('authoritative registry unavailable')
 if not channel_verified:errors.append('destination unavailable')
 return errors
