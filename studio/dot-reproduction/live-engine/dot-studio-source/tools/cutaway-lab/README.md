# CPU cut-section lab
Pinned packages from npm: three-bvh-csg 0.0.18 (MIT) and three-mesh-bvh 0.9.18 (MIT); Three.js 0.184.0 already present. npm pack --ignore-scripts obtains archives; extract into local node_modules. Verify SHA before import. No install hooks in either package. See TOOL_DISCOVERY JSON.
- node csg-proof.mjs uses an actual through-hole subtraction; volume 6 within numerical tolerance, 16 runs.
- node make-housing.mjs produces projects/ac_filter_efficiency/housing.geo.json once. It is a simplified teaching geometry, not an exact appliance part. Runtime loads fixed mesh and animates only rigid parts.
- v4 actual 60-frame AC cutaway lab: 12.6 sec vs v3 21.3 sec; other camera geometry changes also occurred, so speed delta is not attributable solely to CSG. Quality still needs higher-fidelity material and whole voiced scene QA.
