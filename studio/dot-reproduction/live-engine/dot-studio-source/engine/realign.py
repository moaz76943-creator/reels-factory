"""Preserve measured word timings across exact quiet-gap cuts and compare independent ASR."""
import copy,json,math
from caption_ass import normal,word_rows
def realign(old,new,cuts):
    old_words=[w for s in old for w in s['words']]
    new_words=[w for s in new for w in s['words']]
    if not old_words or len(old_words)!=len(new_words) or any(normal(a['word'])!=normal(b['word']) for a,b in zip(old_words,new_words)):raise ValueError('ASR transcript differs')
    def mapped(t):
        shift=0.
        for a,b in cuts:
            if a<t<b:raise ValueError('silence cut crosses a measured word')
            if t>=b:shift+=b-a
        return t-shift
    mapped_rows=[];bad=[];within=0;fallback=[]
    for i,(a,b) in enumerate(zip(old_words,new_words)):
        w=copy.deepcopy(a);w['start']=mapped(float(w['start']));w['end']=mapped(float(w['end']))
        diff=max(abs(w['start']-b['start']),abs(w['end']-b['end']))
        if not math.isfinite(diff):raise ValueError('invalid ASR boundary')
        if diff<=.18 and b['end']>b['start']:within+=1
        elif b['end']<=b['start'] and diff<=.18:
            # New ASR produced no interval; preserve the genuine original measurement
            # transformed by exact silence cuts. This is not an independent word confirmation.
            fallback.append({'index':i,'word':a['word'].strip(),'reason':'zero-length new ASR interval','max_boundary_delta_s':round(diff,4)})
        else:bad.append({'index':i,'word':a['word'].strip(),'max_boundary_delta_s':round(diff,4)})
        mapped_rows.append(w)
    if bad or within/len(old_words)<.95:raise ValueError('independent speech alignment below threshold')
    word_rows([{'words':mapped_rows}])
    return [{'words':mapped_rows}],{'word_count':len(old_words),'independent_valid':within,'independent_fraction':within/len(old_words),'max_boundary_delta_s':.18,'fallback':fallback,'requires_review':bool(fallback)}
