# Check of the first nose only brain (john/door-school a2b4c9d), 24 December

All simulated: still air, middle body, 600 trips a row on 200 practice homes (47200 to 47399). Ranges are 95%, by home.

**Answer:** the scores are true, but she is "always forward" plus right turns close to walls. The turns add no rooms that I can measure.

| | normal power | full power |
|---|---|---|
| moves: forward, right, idle | 91.2%, 8.8%, 0.1% | 81.2%, 18.6%, 0.2% |
| picks right with under 0.45 m ahead | 44% | 52% |
| picks right with over 0.9 m ahead | 0% | 0% |
| trips with only forward moves | 4 of 600 | 1 of 600 |
| saved scores, brain and forward | 0.41 and 0.40 | 0.59 and 0.57 |
| 6 new sets of dice, brain and forward | 0.38 and 0.38 | 0.59 and 0.60 |
| gap over those 6 sets | 0.00 +-0.02 | -0.01 +-0.03 |
| hard hits in each set, brain | all 0 | 22, 20, 28, 28, 25, 23 |
| hard hits in each set, forward | all 0 | 27, 15, 22, 29, 28, 28 |

- **Table:** all the claimed scores recount right. My reflight of forward and the brain gave the saved rows digit for digit. 26 and 26 hits is luck: only 4 trips are the same.
- **Inputs:** 40 numbers, 4 looks of 10: nose, a left slot that never changes, how much each changed, her own 5 moves, a too close flag. Nothing the real Belfy lacks. A failed nose reads 0. I never tested that.
- **Hidden inputs** (full power, 1 set of dice, 0.61 as she is): nose hidden 0.65, and then she only flies forward. Nose scrambled 0.49 (-0.12 +-0.06). No memory 0.63. Own moves hidden 0.63. Only the scramble is a clear change.
- **Why never left or back:** likely because her chip already backs off and steers right by itself near walls, so neither move earns more. That's a guess. Swapping every right for left scored +0.06 +-0.09, so right isn't proven better.
- **Not done:** slower simulator (2 homes flown of 60, says nothing), drawn bodies (the PC was full, no result), hidden inputs at normal power. To go on, in scratchpad/door-check with sim's Python: `drawn.py`, `hide.py 0.6`, `slow.py 47602 58 1 brain forward` (stops itself after about 2 minutes, then start at the next home).
