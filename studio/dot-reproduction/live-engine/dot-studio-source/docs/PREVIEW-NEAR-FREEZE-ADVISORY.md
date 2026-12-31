# Borderline preview motion advisory

An actual low-resolution preview can miss a native freeze-burst because its
small grayscale frame differences straddle 1.0. DOT-061 V2 passed the exact
preview strict gate but native full failed at 13.9 seconds. The preview
measured 1.014 at 13.6, 0.933 at 13.7, 0.94 at 13.8, then 79.216 at 13.9.
The new advisory treats <1.15 for 0.3s then >=20 as a *warning*, not a native
result. V2 detected 12.5–13.9; V3's real spatial wipe removed the warning.
Five previously passing actual previews DOT-057 through DOT-061 produced
zero warnings at the measured threshold; this is a small validation set,
not a universal error rate.

Run the optional preview check before expensive 1080p rendering:
```text
python -m qa.preview_near_freeze_advisory path/to/preview.mp4 --out advisory.json
```
Exit 2 means inspect/fix the indicated boundary, or test a targeted native
window with the exact source and clock. Do not ignore it or downgrade the
strict gate. Never turn an advisory pass into a release decision. A final
native motion gate, actual audio/caption tests and creative review are
still required. The check uses the existing FFmpeg 10fps frame sampler,
with no additional dependencies and no network.
