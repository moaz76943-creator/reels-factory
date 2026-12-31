# 009 — Square wheels can roll smoothly
Status PLAN_READY_ASSETS_PENDING; priority A; exact geometry test required.
Source: original builders' Macalester College report https://www.macalester.edu/mscs/multimedia/squarewheeledbike/squarewheelbike/ and construction mathematics https://www.macalester.edu/mscs/wp-content/uploads/sites/591/2011/07/catenaries.pdf. Equal polygon sides, road follows inverted catenary arcs, ideal square center maintains height. No humans/bicycle riders; only miniature smooth-edged solid blocks and curved track. Claim concerns ideal geometry, no promise of real vehicle performance.
Hook A: "A square wheel can roll smoothly." Hook B: "This square wheel doesn't bounce."
Script: A square wheel can actually roll smoothly. On an ordinary flat road, its center rises and falls as each corner comes down. But change the shape of the road, and something surprising happens. A carefully shaped curved track lets the square roll with its center staying at almost the same height. These curves are called inverted catenaries. The sides and the track fit together as the wheel turns. Sometimes the solution isn't changing the wheel. It's changing the road.

0–2: split studio view stacked vertically; matched square wheels advance one quarter-turn, top flat track center rises, bottom rounded catenary track center stays level. Both moving from frame zero, fixed horizon, no arrows.
2–6: flat track again close angle. Actual rotation around contact point; no sliding through floor.
6–11: same miniature on curved track; trajectory demonstrates smooth center. Visual continuity.
11–17: macro close-up of side rolling against curved track at contact, camera tracks actual rolling motion, no overlay diagrams.
17–22: two complete rotations in matched wide stacked shot; same center reference in scenery (horizontal join on back wall).
22–28: compare motion ending on first position for natural loop.
Asset plan: procedural catenary mesh and rigid mesh with minimal safety fillet. Validate contact distance, no penetration, no slip, center y deviation <=1% of wheel side in ideal geometry; visually mark approximate miniature if fillet changes exactness. Original warm wood/ceramic material only. Foley: Kenney impactWood_medium_000.ogg SHA 1723a9fd25103ed41af06054814e84e65f4a772bac86ab2dc927da93d9592ff5 CC0 for top-wheel corner contacts only, not a musical rhythm; no artificial whoosh.
