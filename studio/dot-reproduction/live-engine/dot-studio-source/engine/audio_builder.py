"""Local FFmpeg audio assembly; only hash-bound CC0 physical cues, never music."""
from __future__ import annotations
import argparse,json,math,re,subprocess,time
from pathlib import Path
from batch import ROOT,repo_file,sha,write
def run(args):
    r=subprocess.run(['ffmpeg','-hide_banner',*map(str,args)],capture_output=True,text=True)
    if r.returncode:raise ValueError('FFmpeg audio stage failed: '+r.stderr[-300:])
    return r.stderr
def duration(p):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)],text=True).strip())
def silences(p,threshold=.45):
    s=run(['-i',p,'-af',f'silencedetect=noise=-42dB:d={threshold}','-f','null','-'])
    starts=[float(x) for x in re.findall(r'silence_start: ([\d.]+)',s)]
    ends=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',s)]
    if len(starts)>len(ends):ends.append(duration(p))
    if len(starts)!=len(ends):raise ValueError('silence parsing failed')
    return list(zip(starts,ends))
def trim(p,out):
    d=duration(p);cuts=[]
    # Keep 0.22s of measured inter-speech silence; only cut the quiet middle.
    for a,b in silences(p):
        if b-a>.45:cuts.append((max(0,a+.11),min(d,b-.11)))
    points=[];start=0
    for a,b in cuts:
        if a>start:points.append((start,a))
        start=b
    if d>start:points.append((start,d))
    if not points:raise ValueError('empty speech track')
    if not cuts:
        run(['-y','-i',p,'-ar','48000','-ac','1','-c:a','pcm_s16le',out]);return cuts
    graph=';'.join(f'[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS[s{i}]' for i,(a,b) in enumerate(points))
    graph+=';' + ''.join(f'[s{i}]' for i in range(len(points)))+f'concat=n={len(points)}:v=0:a=1[m]'
    run(['-y','-i',p,'-filter_complex',graph,'-map','[m]','-ar','48000','-ac','1','-c:a','pcm_s16le',out]);return cuts
def normalise(p,out):
    filt='loudnorm=I=-14:TP=-1:LRA=7'
    s=run(['-i',p,'-af',filt+':print_format=json','-f','null','-'])
    m=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',s,re.S)
    if not m:raise ValueError('loudnorm first-pass JSON absent')
    v=json.loads(m[-1])
    fields=[('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')]
    filt+=':linear=true:'+':'.join(f'{k}={v[j]}' for k,j in fields)
    run(['-y','-i',p,'-af',filt,'-ar','48000','-ac','2','-c:a','pcm_s16le',out])
def check(p):
    s=run(['-i',p,'-af','ebur128=peak=true','-f','null','-'])
    vs=re.findall(r'I:\s*(-?[\d.]+) LUFS',s);ps=re.findall(r'Peak:\s*(-?[\d.]+) dBFS',s)
    if not vs or not ps:raise ValueError('loudness unmeasured')
    gaps=silences(p);i=float(vs[-1]);peak=float(ps[-1]);return {'lufs':i,'true_peak_dbtp':peak,'silences_over_045s':gaps,'pass':-14.5<=i<=-13.5 and peak<=-1 and not gaps}
def recover_loudness(out,work):
    # AAC peak headroom and measured residual correction. Never turn a failed
    # level into a reported pass without measuring the corrected waveform.
    initial=check(out)
    delta=round(-14-initial['lufs'],1)
    if initial['pass'] or abs(delta)<=.5 or initial['true_peak_dbtp']+delta>-1.3:
        return initial
    corrected=Path(work)/'loudness-corrected.wav'
    run(['-y','-i',out,'-af',f'volume={delta}dB',corrected])
    measured=check(corrected)
    if measured['pass']:
        corrected.replace(out)
        measured['residual_gain_db']=delta
        measured['pre_correction_lufs']=initial['lufs']
        return measured
    return initial
def build(voice,cues,out,work):
    work=Path(work);work.mkdir(parents=True,exist_ok=True);out=Path(out);started=time.perf_counter()
    cleaned=work/'speech-trim.wav';cuts=trim(voice,cleaned);d=duration(cleaned)
    if not cues:raise ValueError('real, physically motivated Foley required')
    ins=['-i',cleaned];fx=[];labels=[]
    for i,c in enumerate(cues,1):
        if c.get('license') not in ['CC0','CC0-1.0'] or c.get('type')!='physical_impact' or not c.get('physical_event'):raise ValueError('Foley rights or physical motivation missing')
        p=repo_file(c['path'])
        if sha(p)!=c.get('sha256'):raise ValueError('Foley SHA mismatch')
        a=float(c['at_s']);gain=float(c.get('gain_db',-23))
        if not 0<=a<d or not -35<=gain<=-18:raise ValueError('Foley placement/gain invalid')
        ins+=['-i',p];fx.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=mono,volume={gain}dB,adelay={round(a*1000)}:all=1[f{i}]');labels.append(f'[f{i}]')
    # Mix Foley then duck it against the actual dialogue, preserving narration.
    graph='[0:a]aformat=sample_rates=48000:channel_layouts=mono,asplit=2[v][side];'+';'.join(fx)+';'+''.join(labels)+f'amix=inputs={len(labels)}:normalize=0[foley];[foley][side]sidechaincompress=threshold=0.03:ratio=4:attack=8:release=80[duck];[v][duck]amix=inputs=2:duration=first:normalize=0[out]'
    mixed=work/'mixed.wav';run(['-y',*ins,'-filter_complex',graph,'-map','[out]','-ar','48000','-c:a','pcm_s16le',mixed]);normalise(mixed,out)
    report=recover_loudness(out,work);report.update(duration_s=duration(out),trimmed_gaps=cuts,sha256=sha(out),elapsed_s=round(time.perf_counter()-started,3),word_realign_required=bool(cuts),source_voice_sha256=sha(voice),foley_count=len(cues));write(work/'report.json',report);return report
def main():
    p=argparse.ArgumentParser();p.add_argument('--voice',required=True);p.add_argument('--cues',required=True);p.add_argument('--out',required=True);p.add_argument('--work',required=True);a=p.parse_args()
    r=build(a.voice,json.loads(Path(a.cues).read_text()),a.out,a.work);print(json.dumps(r));return 0 if r['pass'] else 1
if __name__=='__main__':raise SystemExit(main())
