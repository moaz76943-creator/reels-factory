"""Export an exact frame-clock editorial timeline from a verified shotbook."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path
import opentimelineio as otio

def digest(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def export(plan_path,media_path,out):
    plan=json.loads(Path(plan_path).read_text());media=Path(media_path).resolve();out=Path(out)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=nb_frames,r_frame_rate","-of","json",str(media)],text=True))["streams"][0]
    if probe["r_frame_rate"]!="30/1":raise ValueError("30 FPS master required")
    n=int(probe["nb_frames"]);tc=otio.opentime.RationalTime;tr=otio.opentime.TimeRange
    timeline=otio.schema.Timeline(name=plan["topic_id"])
    track=otio.schema.Track(name="Verified visual shots",kind=otio.schema.TrackKind.Video);timeline.tracks.append(track)
    audio=otio.schema.Track(name="Kokoro + physical Foley",kind=otio.schema.TrackKind.Audio);timeline.tracks.append(audio)
    ref=lambda:otio.schema.ExternalReference(target_url=media.name,available_range=tr(tc(0,30),tc(n,30)))
    boundaries=[];previous=0
    for beat in plan["beats"]:
        a=math.ceil(float(beat["start_s"])*30-1e-6);b=math.ceil(float(beat["end_s"])*30-1e-6)
        if a!=previous or b<=a:raise ValueError("noncontinuous timeline")
        clip=otio.schema.Clip(name=beat["composition_id"],media_reference=ref(),source_range=tr(tc(a,30),tc(b-a,30)))
        clip.metadata["visual_state"]=beat["visual_state"];clip.metadata["observable_event"]=beat["observable_event"]
        track.append(clip);boundaries.append([a,b]);previous=b
    if previous!=n:raise ValueError(f"shotbook end {previous} differs from master {n}")
    audio.append(otio.schema.Clip(name="Approved local mix (review only)",media_reference=ref(),source_range=tr(tc(0,30),tc(n,30))))
    timeline.metadata["source_sha256"]=digest(media)
    otio.adapters.write_to_file(timeline,str(out))
    restored=otio.adapters.read_from_file(str(out))
    actual=[[int(c.source_range.start_time.value),int(c.source_range.end_time_exclusive().value)] for c in restored.tracks[0]]
    if actual!=boundaries or restored.duration().value!=n:raise ValueError("OTIO clock round-trip mismatch")
    return {"pass":True,"frames":n,"cuts":len(boundaries)-1,"clips":len(boundaries),"boundaries":boundaries,"media_sha256":digest(media),"native_format":str(out),"scope":"editing metadata only; no content embedded"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan");p.add_argument("media");p.add_argument("out");a=p.parse_args()
    print(json.dumps(export(a.plan,a.media,a.out),indent=2))
