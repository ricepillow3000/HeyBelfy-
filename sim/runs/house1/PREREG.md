Own map, step 1, written 2026-12-16 before any code.
Change: the planner no longer reads the true house. It reads only a map built from her 8 feelers (5 cm squares: unknown / open / wall). Until she has seen the nest she heads for the nearest edge of what she has explored; once seen, she plans to it on her own map. She still knows her own position and heading (a real robot needs odometry for this).
Brain: sim/models/house_safe_seed0.zip, unchanged. Slow-down rule on.
Judge: VALID 2000-2199, levels 0/7/8/9, final run only, no picking.
Cheat-map numbers to compare: L0 200, L7 200, L8 200, L9 164.
Pass: L9 landed >= 100/200, L9 hard hits/trip <= 0.1, L0 landed >= 190/200.
Own map, step 1 note (written before the 200-house run): 10-house check landed 2/10 with the normal timer and 10/10 with 3x time (921 steps). Reporting both; the bar above is judged on the normal timer only.
LiDAR step (HB-342 lane A), written 2026-12-17 before any scoring: only the planner map changes; the brain still gets her 8 feelers at 2 m. Screen: the first 80 VALID houses at level 9, normal timer, slow-down rule on, default 8 rays / 2 m against 36/4, 72/4 and 36/6. The variant with the most landings (fewer hard hits breaks a tie) goes to all 200. Same bar: L9 landed >= 100/200 and hard hits/trip <= 0.1. Default 8/2 must equal the old 28/200 run's setup, so a 10-house old-vs-new check runs first.
LiDAR step update, written 2026-12-17 before any GOVERN=ahead scoring: the GOVERN=1 screen was stopped before it printed anything. The screen now uses the GOVERN=ahead slow-down rule (56/200, hard hits 0.03 on its own), with GOVERN=ahead at 8 rays / 2 m on the same 80 houses as the baseline. Variants, pick rule and bar are unchanged.
