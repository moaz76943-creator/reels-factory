"""Build transparent 94px captions from actual word timestamps, without drawing images."""
from __future__ import annotations
import argparse,json,math,re
from pathlib import Path
from fontTools.ttLib import TTFont
from engine.spoken_tokens import spoken_tokens
FONT=Path(__file__).resolve().parents[1]/'assets/fonts/Montserrat_700Bold.ttf'
SIZE=94
WIDTH=840  # 80..1000, with conservative extra margin for outlines/kerning
MAX_LINES=2
def measure_factory(p=FONT):
    f=TTFont(p);cmap=f.getBestCmap();metrics=f['hmtx'].metrics;scale=SIZE/f['head'].unitsPerEm
    def measure(s):
        if any(ord(c) not in cmap for c in s):raise ValueError('unsupported glyph in approved font')
        return sum(metrics[cmap[ord(c)]][0] for c in s)*scale
    return measure
def preflight_script_width(script,measure=None):
    """Reject an indivisible word before TTS; actual layout stays independently gated."""
    measure=measure or measure_factory()
    bad=[]
    for token in re.findall(r"[^\s]+",script):
        width=measure(token)
        if width>WIDTH:
            bad.append({"token":token,"width_px":round(width,2),"limit_px":WIDTH})
    return bad
def normal(s):return spoken_tokens(s)
def word_rows(asr):
    out=[];last=0
    for s in asr:
        for w in s['words']:
            text=w['word'].strip();a=float(w['start']);b=float(w['end'])
            if not text or any(k in text for k in ['{','}','\\','\n','\r']):raise ValueError('unsafe caption word')
            if not math.isfinite(a+b) or a<last-.011 or b<=a:raise ValueError('invalid/overlapping word timing')
            # ASS centisecond quantization: do not overlap adjacent events.
            a=round(a*100)/100;b=round(b*100)/100
            if b<=a:raise ValueError('word shorter than ASS resolution')
            out.append({'word':text,'start':a,'end':b});last=b
    if not out:raise ValueError('no measured words')
    return out
def collapse_decimal_atoms(rows,script):
    """Keep an exact written decimal on screen as one atom, even if ASR split it.

    Only contiguous measured digit/punctuation rows spelling the exact decimal
    can be merged. No spoken-number substitution or invented decimal point.
    """
    decimal=re.compile(r"(?<![a-z0-9.])\d+\.\d+(?![a-z0-9]|\.\d)",re.I)
    token=re.compile(r"[a-z0-9]+(?:'[a-z]+)?",re.I)
    atoms={len(list(token.finditer(script[:m.start()]))):m for m in decimal.finditer(script)}
    result=[];cursor=0;i=0;merged=[]
    while i<len(rows):
        m=atoms.get(cursor)
        if m is None:
            result.append(rows[i]);cursor+=len(normal(rows[i]['word']));i+=1;continue
        literal=m.group();candidate='';matched=None
        # Decimal parts can occupy one, two or three ASR rows (digits, dot, digits).
        for j in range(i,min(len(rows),i+3)):
            if j>i and rows[j]['start']-rows[j-1]['end']>.30:break
            candidate+=rows[j]['word']
            if re.fullmatch(re.escape(literal)+r'[,;:!?\.]?',candidate):matched=j;break
            if not literal.startswith(candidate):break
        if matched is None:raise ValueError('decimal caption must match the complete measured numeric literal: '+literal)
        suffix=re.match(r'[,;:!?\.]+',script[m.end():]);visible=literal+(suffix.group() if suffix else '')
        result.append({'word':visible,'start':rows[i]['start'],'end':rows[matched]['end']})
        if matched>i:merged.append({'literal':literal,'measured_rows':matched-i+1,'start':rows[i]['start'],'end':rows[matched]['end']})
        cursor+=len(normal(literal));i=matched+1
    return result,merged
def join_display(rows,active=None):
    # ASR sometimes splits a written compound as "Wi", "-Fi". Preserve
    # both measured clocks but never show an artificial space before the hyphen.
    out=''
    for row in rows:
        raw=row['word']
        visible=(r'{\c&H00C8FF&}'+raw+r'{\c&HFFFFFF&}') if row is active else raw
        out+=(' ' if out and not raw.startswith('-') else '')+visible
    return out

def layout(words,measure):
    # Generate line splits for bounded phrase; prefer balanced two lines over orphan.
    opts=[];joined=join_display(words)
    if measure(joined)<=WIDTH:return [words]
    for i in range(2,len(words)-1):
        a,b=words[:i],words[i:]
        if b[0]['word'].startswith('-'):continue
        wa=measure(join_display(a));wb=measure(join_display(b))
        if max(wa,wb)<=WIDTH:opts.append((abs(wa-wb),[a,b]))
    return min(opts,key=lambda x:x[0])[1] if opts else None
def script_boundaries(rows,script):
    # The synthesised sentence punctuation comes from the exact script, not
    # punctuation guessed by ASR. ASR still supplies every clock boundary.
    tokens=list(re.finditer(r"[a-z0-9]+(?:'[a-z]+)?",script,re.I));cursor=0
    for row in rows:
        n=len(normal(row['word']))
        if not n or cursor+n>len(tokens):raise ValueError('invalid script token alignment')
        end=tokens[cursor+n-1].end()
        following=script[end:tokens[cursor+n].start()] if cursor+n<len(tokens) else script[end:]
        row['sentence_end']=bool(re.search(r'[.!?](?:["\']*)\s*$' if cursor+n==len(tokens) else r'[.!?](?:["\']*)\s+',following))
        # Use text directly from script for exact single-token rows, while
        # preserving ASR split tokens (e.g. Wi / -Fi) and measured times.
        if n==1:
            original=tokens[cursor].group()
            if normal(original)==normal(row['word']):
                suffix=re.match(r"[,.:;!?]+",following)
                # Preserve a split hyphen only when the exact script contains it.
                prefix='-' if row['word'].startswith('-') and tokens[cursor].start()>0 and script[tokens[cursor].start()-1]=='-' else ''
                row['word']=prefix+original+(suffix.group() if suffix else '')
        cursor+=n
    if cursor!=len(tokens):raise ValueError('script token alignment incomplete')
    return rows

def groups(words,measure):
    # Keep measured split compound tokens in an atomic layout unit. Independent
    # ASS events retain their own clocks, but neither a phrase nor a line starts
    # with a suffix (e.g. four / -page, two / -sided).
    units=[]
    for row in words:
        if row['word'].startswith('-'):
            if not units or units[-1][-1].get('sentence_end'):
                raise ValueError('orphan compound suffix')
            units[-1].append(row)
        else:units.append([row])
    result=[];current=[]
    for unit in units:
        first=unit[0];trial=current+unit
        split=(bool(current and current[-1].get('sentence_end')) or len(trial)>7 or
               (trial[-1]['end']-trial[0]['start'])>2.9 or
               bool(current and first['start']-current[-1]['end']>.30) or layout(trial,measure) is None)
        if split and current:
            result.append(layout(current,measure));current=unit[:]
        else:current=trial
        if len(current)>7 or current[-1]['end']-current[0]['start']>2.9 or layout(current,measure) is None:
            raise ValueError('atomic compound cannot fit in 94px safe area or timing')
    if current:result.append(layout(current,measure))
    return result
def stamp(t):
    n=round(t*100);hr,n=divmod(n,360000);m,n=divmod(n,6000);s,cs=divmod(n,100)
    return f'{hr}:{m:02}:{s:02}.{cs:02}'
HEADER="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Montserrat,94,&H00FFFFFF,&H00FFFFFF,&H00201C19,&HFF000000,-1,0,0,0,100,100,0,0,1,3,0,5,80,80,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
def build(asr,script,measure):
    measured=word_rows(asr)
    words,decimal_merges=collapse_decimal_atoms(measured,script)
    spoken=normal(' '.join(w['word'] for w in words));expected=normal(script)
    if spoken!=expected:raise ValueError('ASR words differ from script; no invented alignment')
    words=script_boundaries(words,script)
    events=[];widths=[];max_error=0.;active_color=r'{\c&H00C8FF&}';white=r'{\c&HFFFFFF&}'
    for g in groups(words,measure):
        flat=[w for line in g for w in line]
        widths.extend(measure(join_display(line)) for line in g)
        for w in flat:
            lines=[join_display(line,active=w) for line in g]
            body=r'{\an5\pos(540,1450)}'+r'\N'.join(lines)
            events.append(f"Dialogue: 0,{stamp(w['start'])},{stamp(w['end'])},Caption,,0,0,0,,{body}")
    return HEADER+'\n'.join(events)+'\n',{'words':len(measured),'events':len(events),'decimal_atoms_merged':decimal_merges,'max_width_px':round(max(widths),2),'font_px':SIZE,'transparent':True,'safe_y_center':1450,'end_s':words[-1]['end'],'status':'ASS_LAYOUT_AND_ASR_MATCH_ONLY'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--asr',required=True);p.add_argument('--script',required=True);p.add_argument('--out',required=True);p.add_argument('--report',required=True);a=p.parse_args()
    out,report=build(json.loads(Path(a.asr).read_text()),Path(a.script).read_text(),measure_factory())
    Path(a.out).write_text(out);Path(a.report).write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=='__main__':main()
