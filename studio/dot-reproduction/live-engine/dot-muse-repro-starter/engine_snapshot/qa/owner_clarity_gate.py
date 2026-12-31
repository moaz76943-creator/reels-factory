"""Owner's practical clarity gate: explicit benefit and plain Arabic.
A documented editorial review contract, not an automated taste score.
"""
import argparse,json,re
from pathlib import Path
def evaluate(data):
    errors=[]
    for key in ('viewer_problem','viewer_action','viewer_benefit','first_spoken_line','arabic_opening','arabic_plain_summary','observed_before','observed_after','why_it_matters'):
        if not isinstance(data.get(key),str) or not data[key].strip():
            errors.append('missing '+key)
    flags=('benefit_explicit_in_first_line','plain_arabic_matches_action','visual_demonstrates_same_concept','no_claim_beyond_evidence','translation_readable_to_nonspecialist')
    for key in flags:
        if data.get(key) is not True:errors.append('editorial review not passed: '+key)
    for key in ('arabic_opening','arabic_plain_summary'):
        if len(re.findall(r'[\u0600-\u06ff]',str(data.get(key,''))))<10:errors.append('Arabic evidence absent: '+key)
    if data.get('owner_rejected_version') is True:errors.append('owner rejected this rendition')
    if not data.get('evidence_sha256') or not re.fullmatch(r'[a-f0-9]{64}',data['evidence_sha256']):errors.append('actual audition file identity missing')
    return {'pass':not errors,'errors':errors,'scope':'documented local semantic check; human owner can reject regardless of this result; no publication'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--report',required=True);a=p.parse_args();r=evaluate(json.loads(Path(a.input).read_text()));Path(a.report).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r));raise SystemExit(not r['pass'])
