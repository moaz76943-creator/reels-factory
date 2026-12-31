# Dot Reels Studio
Independent, CPU-oriented English educational short-film studio. Independent public GitHub target requested; local branches prepared, remote not authenticated. No changes to other repos, no paid services or music. Production matrices isolate 5–10 jobs. This is a production workflow around existing tools, not a new renderer.

## Start
1. Read `docs/DIRECTOR.md` and `docs/TOOLS.md`; record owner feedback under `results/`.
2. Copy `templates/project.json` into a new project. Reserve unique topic ID, cite factual sources, lock script and shotbook. Create time-mapped voice, references and documented rights.
3. Run `python studio.py plan projects/<name>/project.json`. Fix all fails. Generate or obtain authorized assets only, with SHA-256 and provenance.
4. `python studio.py doctor` checks actual installed Givemotion and FFmpeg. Use existing Givemotion skill; render a 3-second AUDIO+VISUAL preview via `python studio.py preview PROJECT COMPOSITION OUTPUT.mp4`. Inspect the first three seconds, not just metrics. Do not deliver a test as a complete reel.
5. Finish shots using the same asset identity, record actual measured word timings and cut points. Render using the Givemotion CLI, attach male voice/audio through FFmpeg/libass. 
6. `python studio.py review PROJECT MP4` runs the existing library guards plus stream/audio/approval checks. Read the review JSON *and* contact sheet. Official API scheduling only after exact-output mechanical, Gemini and tools gates, with verified channel and registry.
7. `python -m unittest discover -s tests -v` verifies fail-closed validation. Store a negative control; never edit expected checks to pass a weak reel.

The owner rejected cardboard v3 in its entirety. The 19-second scene-pulse dead zone is a permanent negative control. Do not reuse the custom Canvas renderer. A failed item no longer blocks another independent eligible reel.

## Parallel production
Read docs/PARALLEL_OPERATIONS.md. Run the batch preflight and tests locally, then dispatch the production workflow only after GitHub authorization and truthful per-item sources. Never assume a candidate queue is an eligible production batch.

## Muse independent model guide
Read [multi-model operations](docs/MUSE_MULTI_MODEL_OPERATIONS_AR.md) and [plain Arabic / practical clarity gate](docs/OWNER_20261231_PLAIN_LANGUAGE_GATE.md) before choosing a topic. Each model owns a distinct bank and lab branch, no centralized waiting. Owner rejection overrides local QA.
