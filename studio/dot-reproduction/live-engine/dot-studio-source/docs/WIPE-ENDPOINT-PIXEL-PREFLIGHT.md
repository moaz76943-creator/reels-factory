# Verify a matched visual transition really changes state

A moving separator is not proof that the destination image is visible. On the solar-cell hook the target clean layer was behind the dust layer, while movement still rendered. Inspect the actual result. Set the intended cover layer above the base during the comparison and reset the order on the next shot.

For a matched wipe, this **additional** gate compares one decoded actual endpoint to two independently matched reference images in an overlay-free region. Before running, align both references using the same verified source camera, field of view, viewport and geometry at the designated frame. Use references with the same exact pixel dimensions; the gate does not resize or guess alignment. The ROI must exclude title, subtitles, stripe, or other overlays. If references are not distinct or matched, stop this test, inspect the evidence, and fix the fixture rather than changing thresholds.

```sh
python qa/wipe_endpoint_gate.py --video reviewed-preview.mp4 --frame 54 \
 --target-ref matched-target.png --other-ref matched-base.png \
 --width 540 --height 960 --roi 75 385 390 245 --out wipe-endpoint.json
python -m unittest discover -s tests -p test_wipe_endpoint_gate.py
```

Measured real negative and positive controls: DOT-058 hook A, at frame 54, MAE target 19.44, base 7.49, FAIL (target not visible); hook A2 explicit z-index fixed, MAE target 4.70, base 21.88, PASS. Reference state separation 20.38. The gate tests target advantage >=3, relative target/base error <=.75 and reference separation >=8. These are a conservative local engineering check, not a universal visual classifier or audience score. Keep the actual creative view and final mechanical/quality review mandatory; do not call a wipe successful merely because the check passes. No publishing or network installation occurs here.
