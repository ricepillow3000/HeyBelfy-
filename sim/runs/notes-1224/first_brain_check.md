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

# Check of run 2, the one with guessing (0e5675d, draft PR 283), 24 December

**Answer: the win holds.** My rule, written first: the whole 95% range of the gap must be above 0 at both powers, on new homes, over 6 sets of dice. Simulated, still air, middle body, 0.90 m doors.

| new rooms a trip | normal power | full power |
|---|---|---|
| saved rows, run 2 and forward | 0.53 and 0.40 | 0.76 and 0.57 |
| same homes, 6 new sets of dice | 0.59 and 0.38, gap +0.21 +-0.07 | 0.77 and 0.60, gap +0.17 +-0.07 |
| **140 new homes, 6 sets of dice** | **0.61 and 0.38, gap +0.22 +-0.07** | **0.82 and 0.62, gap +0.20 +-0.07** |
| hard hits a set, new homes, run 2 | all 0 | 22, 14, 16, 16, 27, 24 |
| hard hits a set, new homes, forward | all 0 | 12, 17, 26, 21, 17, 13 |

- **Rows:** both flew again exactly like the saved ones, 600 of 600 trips each, from the same starts. Right player in each row.
- **Moves:** normal power 66.5% forward, 31.3% left. Full power 59.6% forward, 29.0% left, 4.6% right, 3.3% back. Left comes mostly near walls: 60% of looks under 0.45 m, 1% past 2.5 m (normal power).
- **She uses her nose** (new homes, 1 set of dice). As she is 0.64 and 0.81. Nose hidden 0.39 and 0.65, the same as always forward. Flying another trip's moves 0.36 and 0.43. No memory 0.39 and 0.64, so she needs her memory too. Own moves hidden 0.15 and 0.25.
- **Nothing extra goes in:** the same 40 numbers, and the saved brain has no guessing part. A copy I built with torch picked the same move 5,000 of 5,000 times.
- **Not proven:** that guessing is the reason (1 run against 1), drawn bodies, the slower simulator, moving air. On the old homes at full power she hit hard a bit more, +0.015 +-0.011 a trip. On the new ones +0.005 +-0.015.
- **Homes:** 47660 to 47699 and 47900 to 47999 are used now. I left 47700 to 47899 for the morning look. The nose test was cut from 3 sets of dice to 1, before I saw any of it, because the first try ran out of time.
