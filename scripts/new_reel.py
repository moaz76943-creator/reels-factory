#!/usr/bin/env python3
"""Create a new reel script file from the template: new_reel.py "topic" """
import sys, re, pathlib, datetime
root = pathlib.Path(__file__).resolve().parent.parent
if len(sys.argv) < 2:
    sys.exit("usage: new_reel.py <topic>")
topic = " ".join(sys.argv[1:])
slug = re.sub(r"[^\w]+", "-", topic, flags=re.UNICODE).strip("-")[:40] or "reel"
out = root / "examples" / f"{datetime.date.today()}-{slug}.md"
out.write_text((root / "templates/reel-script.md").read_text().replace("{{TOPIC}}", topic))
print("created", out)
