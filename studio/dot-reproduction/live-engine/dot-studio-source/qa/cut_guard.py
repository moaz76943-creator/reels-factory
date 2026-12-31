#!/usr/bin/env python3
"""Cut guard: no transition may cut a sentence (stdlib, MIT, ours).
Input JSON: {"cuts":[t,...], "sentences":[[start,end],...],
 "captions":[[start,end],...], "duration":35}
Rules (permanent order): sentence completes before transition, safe
silence tail, no early/late caption across a cut.
Optional --wav voice.wav: RMS in +-0.12s around each cut; loud speech
at the cut instant is a defect even if timings claim a gap.
Exit 1 on any defect. Timing truth still needs human listening."""
import argparse, json, math, struct, sys, wave

def check(plan, tail=0.18, cap_tol=0.12):
    cuts=sorted(plan.get("cuts",[])); sents=plan.get("sentences",[])
    caps=plan.get("captions",[]); dur=plan.get("duration")
    d=[]
    for c in cuts:
        for s,e in sents:
            if s+0.05 < c < e-0.02:
                d.append(f"cut {c:.2f}s inside sentence [{s:.2f},{e:.2f}]")
            elif 0 <= c-e < tail:
                d.append(f"cut {c:.2f}s only {c-e:.2f}s after sentence end {e:.2f} (tail<{tail})")
            elif 0 <= s-c < 0.05:
                d.append(f"cut {c:.2f}s clips sentence start {s:.2f}")
        for s,e in caps:
            if s+cap_tol < c < e-cap_tol:
                d.append(f"cut {c:.2f}s inside caption [{s:.2f},{e:.2f}]")
    for (s,e) in caps:
        near=[(a,b) for a,b in sents if abs(a-s)<1.0 or (a<=s<=b)]
        if near and s < near[0][0]-cap_tol:
            d.append(f"caption {s:.2f} starts before speech {near[0][0]:.2f}")
    if dur:
        if cuts and dur-cuts[-1] < 0.4:
            d.append(f"last cut {cuts[-1]:.2f} leaves <0.4s loop tail")
        for a,b in zip(cuts,cuts[1:]):
            if b-a < 0.8: d.append(f"cuts {a:.2f}->{b:.2f} flash scene <0.8s")
    return d

def wav_rms_at(path, t, win=0.12):
    with wave.open(path) as w:
        sr=w.getframerate(); n=w.getnframes(); ch=w.getnchannels(); sw=w.getsampwidth()
        start=max(0,int((t-win)*sr)); count=min(n-start,int(2*win*sr))
        if count<=0: return 0.0
        w.setpos(start); raw=w.readframes(count)
    if sw!=2: raise ValueError("only 16-bit wav")
    vals=struct.unpack(f"<{len(raw)//2}h",raw)
    if ch>1: vals=vals[::ch]
    return math.sqrt(sum(v*v for v in vals)/len(vals))/32768 if vals else 0.0

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("plan")
    ap.add_argument("--wav"); ap.add_argument("--tail",type=float,default=0.18)
    ap.add_argument("--rms-max",type=float,default=0.03)
    a=ap.parse_args(); plan=json.load(open(a.plan))
    defects=check(plan,tail=a.tail)
    rms={}
    if a.wav:
        for c in plan.get("cuts",[]):
            r=wav_rms_at(a.wav,c); rms[str(c)]=round(r,4)
            if r>a.rms_max: defects.append(f"speech RMS {r:.3f} at cut {c:.2f}s (>{a.rms_max})")
    print(json.dumps({"pass":not defects,"defects":defects,"cut_rms":rms},ensure_ascii=False))
    return 0 if not defects else 1
if __name__=="__main__": sys.exit(main())
