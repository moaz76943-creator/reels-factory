# Owner decision — non-blocking production (31 Dec)
This is Dot's separate local repository. Public GitHub target requested: `dot` under the authorized owner account. No other repository is modified. No API keys, private configuration or account IDs belong here.

## What actually works
- Git branches `prod-factory` and `lab-visuals`; workflow snapshots the production commit, validates 5–10 entries, rejects malformed rows individually, passes only accepted IDs into a 10-wide matrix with `strategy.fail-fast: false`. Each job writes its own reports and artifacts. Production never checks out mutable lab code.
- Native Givemotion/Three.js sample previously rendered; current full video runner uses that installed renderer and FFmpeg two-pass loudness. No claim of direct raw pipe or <90s performance yet.
- Actual per-item evidence ledger times subprocess execution and checks license, status and output digests. The final gate requires 20 unique tools; the current toolchain does **not** meet that count. Never count unused imports, aliases, a package's transitive dependencies or test fixtures.
- Explicit 12:00/20:00 Amman slot and source-topic duplicate check, validated ID and registry. Similarity uses token Jaccard as a baseline, not semantic equivalence; stronger classifier belongs in lab with a measured false-positive set.
- Live Gemini REST adapter is implemented and guarded against unverified billing/free-tier status, missing API key, large inline file, malformed response and wrong SHA. Never simulate a receipt as real. Official documentation: https://ai.google.dev/api/generate-content and https://ai.google.dev/gemini-api/docs/video-understanding.
- Audio gates: -14 ±0.5 LUFS, <=-1.0 dBTP, silence <=0.45s. Further speech/alignment/visual detector gates not yet implemented, thus no live release.
- Public standard GitHub-hosted runners have free execution subject to capacity and terms: https://docs.github.com/en/actions/reference/runners/github-hosted-runners. Matrix concurrency is an upper bound, not a guarantee of ten simultaneously allocated machines. https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/run-job-variations.

## Current real run
Five candidate queue entries. Preflight accepted 0, quarantined 5 in ~0.006 sec because actual project assets, voice, production manifest, destination and published-idea registry are not verified. Synthetic test with four valid fixture rows and one invalid row: 4 proceed, 1 quarantines. Tests are not videos. No final output passed, no Gemini calls or publishing occurred.

## Remaining deployment gates
1. Authorize GitHub CLI on the cloud computer and confirm target repo name/account. `gh auth status` currently unauthenticated; no remote is configured. Existing publisher checkout cannot be read through unauthenticated CLI.
2. Confirm authoritative channel table and unique prior ideas through the existing approved publisher; no guessed channel IDs or overwrites. Configure secret keys only in GitHub Secrets. Do not insert any into public source.
3. Populate real per-item composition, verified source/voice/Foley and ASS assets; validate captions at 94px in safe boxes, implement independently tested MediaPipe/animal and alignment checks, actual audit for >=20 justified OSS tools, benchmark direct-pipe Playwright/HyperFrames in lab rather than replace a running renderer.
4. Test official Gemini free project using one eligible output. Only when genuine gate passes, integrate documented official publisher via its authenticated API and receipt/idempotency contract. No browser upload. Until then output is quarantined or held, never labeled scheduled. No actual scheduler module is connected yet.
5. Promote only a measured improvement from lab to production. GitHub Actions is not a guarantee of unlimited provider quota or free external APIs.

## Caption lab, 02:04 Amman
FontTools with bundled Montserrat OFL-1.1 builds actual word-synced ASS at 94px; transparent and bounded. Real ASR from previous rejected video (audio only for regression, never republish) matched 68/68 words; 265-frame libass black-background test, 221 nonempty, actual pixel bounds x272..807,y1374..1529 inside owner safe zone. This is a caption component proof, not a release. Recipe now wired into individual run and verifies expected SHA. 15 unit tests passed.

## Audio lab, 02:05 Amman
Existing Pocket TTS candidate (previous video rejected; audio not final) had 1.161s quiet gap. Deterministic trim kept 0.22s; three hypothetical physical contact cues using two Kenney CC0 impact samples with verified SHA; ducking and two-pass FFmpeg normalization. Result 25.7115s, -13.9 LUFS, -4.1dBTP, no gap over 0.45s. Local Whisper exact 68-word transcript, 67/68 valid independent boundaries within 180ms; A has a zero-length interval, original measured time retained after deterministic cut, flagged for review. Actual audio and visual must be aligned per shot before release; test not a published reel. Prepared mix and captions now checked before rendering.

## 02:35 Amman: actual review render
Cardboard 25.7s / 771 full-resolution frames with 6 original image assets and true Three.js subject motion. Givemotion 218.3 seconds, 2 targeted partial repairs 30.0s and 27.9s. Final scene pulse 24, longest gap 3.5s PASS, freeze-burst cycles 3 PASS, technical delivery PASS, -13.9 LUFS, -4.1dBTP, no >0.45s silence. Delivered review only. Visual 3D mockup is visibly less realistic than generated photo shots; no Gemini/20-tool/owner gate completed, and not scheduled. Next independently planned metal-vs-wood project has 2 matching initial/reveal original stills and sourced thermal explanation. No verified published registry.
