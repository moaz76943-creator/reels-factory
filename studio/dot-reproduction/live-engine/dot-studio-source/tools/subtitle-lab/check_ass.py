"""Independent ASS parser check; no modification or subtitle rewrite."""
import argparse,json,time
from pathlib import Path
import pysubs2

def inspect(ass,clock):
    t=time.monotonic()
    subs=pysubs2.load(str(ass),encoding="utf-8")
    words=[w for segment in json.loads(Path(clock).read_text()) for w in segment["words"]]
    events=subs.events
    expected=[(round(w["start"]*100)*10,round(w["end"]*100)*10) for w in words]
    actual=[(x.start,x.end) for x in events]
    style=subs.styles["Caption"]
    no_overlap=all(events[i].end<=events[i+1].start for i in range(len(events)-1))
    expected_style=(style.fontsize==94 and style.fontname=="Montserrat" and style.backcolor.a==255 and style.borderstyle==1)
    return {"pass":actual==expected and no_overlap and expected_style,
            "events":len(events),"word_clocks_exact":actual==expected,"no_overlapping_events":no_overlap,
            "94px_transparent_style":expected_style,"first_4_texts":[x.plaintext for x in events[:4]],
            "seconds":round(time.monotonic()-t,5)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("ass");p.add_argument("clock");a=p.parse_args();r=inspect(a.ass,a.clock);print(json.dumps(r));raise SystemExit(not r["pass"])
