# Diagnosing the actual motion of a reviewed director

This optional lab utility uses the existing pinned Playwright and Chromium
browser. It does not install dependencies, render a new video, or change the
production job. Only run it on a reviewed local director, with the exact source
SHA from its render receipt. The browser uses its sandbox and disallows network
requests. The source must have its verified local assets available.

Run under the studio's already verified runtime with its Chromium executable
and local Playwright module explicitly selected:

```text
node qa/capture_motion_trace.mjs DIRECTOR.html EXACT_SHA256 75 PLAYWRIGHT_INDEX.mjs - OUT.ndjson.gz
python qa/motion_trace_check.py OUT.ndjson.gz --frame 45 --expected macroClean --candidates macroClean macroDust --out diagnosis.json
```

For a complete approved scene, use the actual frame count from its receipt and
the real ASR word timing JSON instead of `-`. The compressed record captures
each callback's computed transform, transform origin, opacity, z-index, clip
path, filter, blend mode, bounds, visible text, word timing, and layout hit
stack at nine sampled positions.

A hit stack is **not** a pixel-visibility test; transparency, clipping,
pointer-events, canvas and occlusion can differ. The layout check is a
diagnostic to identify the likely cause; retain the independent decoded-video
wipe endpoint QA and the creative review, especially for composited scenes.

Observed on Chromium 141.0.7390.0: solar Hook A frame 45 had macroDust above
macroClean despite a completed wipe. Hook A2 had macroClean above macroDust,
with its computed z-index 2. This matched the earlier independent endpoint
pixel experiment. Neither the trace nor a passing diagnostic proves a video
is approved or that another machine reproduced it.

Tool: existing Playwright, Apache-2.0. No extra dependency needed.
Reference: https://playwright.dev/docs/trace-viewer
