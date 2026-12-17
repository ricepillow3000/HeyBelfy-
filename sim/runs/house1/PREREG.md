Own map, step 1, written 2026-12-16 before any code.
Change: the planner no longer reads the true house. It reads only a map built from her 8 feelers (5 cm squares: unknown / open / wall). Until she has seen the nest she heads for the nearest edge of what she has explored; once seen, she plans to it on her own map. She still knows her own position and heading (a real robot needs odometry for this).
Brain: sim/models/house_safe_seed0.zip, unchanged. Slow-down rule on.
Judge: VALID 2000-2199, levels 0/7/8/9, final run only, no picking.
Cheat-map numbers to compare: L0 200, L7 200, L8 200, L9 164.
Pass: L9 landed >= 100/200, L9 hard hits/trip <= 0.1, L0 landed >= 190/200.
Own map, step 1 note (written before the 200-house run): 10-house check landed 2/10 with the normal timer and 10/10 with 3x time (921 steps). Reporting both; the bar above is judged on the normal timer only.
