"""Read-only handoff verification, NOT a publication/approval gate."""
from __future__ import annotations
import argparse, hashlib, json, re, time
from pathlib import Path

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def verify(manifest, root, remote=None, prior_shas=(), rejected_shas=()):
    errors=[];seen=set();keys=set();names=set();nbytes=0
    root=Path(root).resolve();items=manifest.get('items',[])
    if not items:errors.append('empty batch')
    for item in items:
        name=item.get('file','');key=item.get('topic_key','');sha=item.get('master_sha256','')
        if not (re.fullmatch(r'[0-9]{3}-[a-z0-9_]+\.mp4',name) and Path(name).name==name):
            errors.append('unsafe filename: '+str(name));continue
        if not key or key in keys:errors.append('missing/repeated concept: '+str(key))
        if not re.fullmatch(r'[a-f0-9]{64}',sha) or sha in seen:errors.append('bad/repeated SHA: '+name)
        if sha in prior_shas:errors.append('already delivered: '+name)
        if sha in rejected_shas or item.get('owner_rejected') is True:errors.append('rejected version: '+name)
        if item.get('review_status')!='PENDING_MUSE_GATES':errors.append('not a pending review candidate: '+name)
        if name in names:errors.append('repeated file: '+name)
        keys.add(key);seen.add(sha);names.add(name)
        if not item.get('english_script','').strip():errors.append('missing English script: '+name)
        if len(re.findall(r'[\u0600-\u06ff]',item.get('arabic_translation','')))<40:errors.append('missing Arabic translation: '+name)
        if not item.get('sources') or not all(x.get('url','').startswith('https://') for x in item['sources']):errors.append('missing source references: '+name)
        p=root/name
        if p.is_symlink() or not p.is_file() or p.resolve().parent!=root:errors.append('missing or unsafe local file: '+name);continue
        size=p.stat().st_size;nbytes+=size
        if size!=item.get('master_bytes') or digest(p)!=sha:errors.append('local bytes/hash mismatch: '+name)
        if remote is not None:
            rows=[x for x in remote if x.get('name',x.get('title'))==name]
            if len(rows)!=1:errors.append('remote file absent or duplicated: '+name)
            elif int(rows[0].get('bytes',rows[0].get('size',-1)))!=size:errors.append('remote size mismatch: '+name)
    return {'pass':not errors,'errors':errors,'count':len(items),'local_bytes':nbytes,'scope':'local SHA and remote metadata size/name only; no remote content SHA, rights, Gemini, schedule or publish confirmation'}

def main():
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--remote',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    m=json.loads(a.manifest.read_text());r=json.loads(a.remote.read_text()).get('verified') if a.remote else None
    t=time.monotonic();result=verify(m,a.manifest.parent,r);result['seconds']=round(time.monotonic()-t,4);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return 0 if result['pass'] else 1
if __name__=='__main__':raise SystemExit(main())
