# Preflight: title/tag collision

When the scene uses a separate title and tag, use the existing pinned renderer and the verified local Playwright dependency to measure their actual DOM on every authored frame **before** the expensive full render. This is an extra quality check, not an alternative to final-pixel, caption, audio or creative review. On templates with other IDs, pass the corresponding --title and --tag to the gate. For templates without both, use the template's own layout test instead.

```sh
tools/renderer-runtime/run.sh node qa/capture_overlay_geometry.mjs \
  reviewed-director.html 760 /path/to/verified/playwright/index.mjs geometry.ndjson
python qa/overlay_geometry_gate.py --trace geometry.ndjson --frames 760 --out geometry.json
python -m unittest discover -s tests -p test_overlay_geometry_gate.py
```

Use only reviewed, trusted local assets and pinned dependencies; this does not install or authorize unknown files or replace normal security and dependency checks. External page fetches are blocked by the capture utility and browser sandbox stays enabled. A missing dependency or refused execution means hold this job, not alter the checks or fake geometry.

Measured negative control: DOT-056 v4, 760 frames, 433 active tags, 57 title/tag collision frames, minimum gap -32.70 px. Fixed v5: same 760 frames, 433 active tags, 0 collisions, min gap 51.53 px. Keep title short and compute tag position from its actual rendered bottom plus clearance rather than a fixed y offset. For 1080x1920 this check requires at least 19 px separation and tags above y1280. The gate fails on malformed traces, missing frames, missing labels, or no active-label evidence; it is not a universal visual classifier.

The kettle hook negative control demonstrated a separate CSS problem: a descendant set to visible can render even if its parent is hidden. Inherit the parent's visibility or suppress the whole inactive panel, and visually verify the actual clip. See [CSS 2 visual effects](https://www.w3.org/TR/CSS22/visufx.html) and [Playwright network controls](https://playwright.dev/docs/network). Do not add another renderer or disable sandboxing to fix this.
