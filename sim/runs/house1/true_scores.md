# Belfy's true scores

Scored 23 December 2026. Old code is commit 2d29b5e. New code is this change. Both flew the same practice homes, from 10000 up, with the brain `house_safe_seed0.zip`. No sealed home (2000 to 2199) was flown for these scores.

## What was wrong

1. Every trip was set up in a little 4 x 4 m practice room first, then moved into its home. Three things from that room came along: the clock, the memory of where the nest is, and the spot her stuck count starts from. In homes 10000 to 10039 the flight log had the wrong clock in 40 of 40, the wrong nest memory in 27 of 40 and the wrong stuck spot in 40 of 40, on every level. The scored trips (`split.py`) only had the wrong stuck spot.
2. A touch was called a hard hit by her whole speed, so sliding along a wall counted too. Now only the speed into the wall counts, and the limit is still 0.12 m/s.

## The flight log (`fly_log.py`), 40 homes a level

"True" is the old flight counted with the new rule.

| Level | Landed, old | Landed, new | Hard hits, old | Old flights, true | Hard hits, new |
|---|---|---|---|---|---|
| 0 | 31 | 39 | 0 | 0 | 0 |
| 1 and 2 | 34 | 38 | 3 | 2 | 0 |
| 3 and 4 | 29 | 32 | 25 | 14 | 24 |
| 5 | 31 | 34 | 19 | 11 | 15 |
| 6 | 30 | 37 | 9 | 6 | 4 |
| 7 | 30 | 31 | 51 | 32 | 61 |
| 8 | 25 | 22 | 74 | 50 | 84 |
| 9 | 8 | 5 | 47 | 27 | 76 |
| 10 | 0 | 0 | 54 | 36 | 171 |

Big homes look worse now because her clock is fair, so she flies almost 4 times longer on level 10 and touches more. She got lost there before too.

## The scored trips (`split.py`, `drafts.py`), with her map and slow-down rule

| What | Level | Homes | Landed, old | Landed, new | Hard hits, old | Old flights, true | Hard hits, new |
|---|---|---|---|---|---|---|---|
| Empty house | 0 | 40 | 40 | 40 | 0 | 0 | 0 |
| Empty house | 9 | 40 | 40 | 40 | 0 | 0 | 0 |
| Empty house | 10 | 40 | 30 | 30 | 1 | 0 | 0 |
| People standing | 9 | 40 | 40 | 40 | 2 | 0 | 0 |
| People standing | 10 | 20 | 17 | 17 | 1 | 0 | 0 |
| People walking | 9 | 40 | 40 | 40 | 0 | 0 | 0 |
| People walking | 10 | 20 | 10 | 8 | 1 | 0 | 0 |
| Air moving 0.02 m/s | 9 | 40 | 40 | 40 | 2 | 0 | 0 |
| Air moving 0.05 m/s | 9 | 40 | 39 | 39 | 30 | 0 | 0 |
| Air moving 0.10 m/s | 9 | 40 | 39 | 39 | 101 | 16 | 18 |
| Sight 3 cm off | 9 | 20 | 18 | 18 | 0 | 0 | 0 |
| Sight 6 cm off | 9 | 20 | 10 | 10 | 0 | 0 | 0 |
| 1 in 10 looks missing | 9 | 20 | 20 | 20 | 0 | 0 | 0 |
| 6 cm off and 1 in 10 missing | 9 | 40 | 30 | 30 | 0 | 0 | 0 |
| Real apartment site210 | - | 20 | 17 | 17 | 0 | 0 | 0 |
| Real apartment site85 | - | 20 | 20 | 20 | 0 | 0 | 0 |

10 against 8 of 20 is too few homes to say she got worse.

## Published numbers that need to change

I changed none of these.

Practice numbers, ready to replace:

| Where | Says | Should say |
|---|---|---|
| `l10_practice_fill.txt`, `handoff-2026-12-21.md` | 33 of 40 on level 10 | 30 of 40. Old code on today's main gets 30 too, so this drop came from newer work, not from these bugs |
| `walk4_practice_L10_20.txt` | 10 of 20, 1 hard hit | 8 of 20, 0 hard hits |
| Real apartments, `handoff-2026-12-18.md` | 20 of 20 and 20 of 20 | 17 of 20 and 20 of 20. Old code on today's main gets the same, so this drop came from newer work, not from these bugs |
| `map_score_practice.txt` | 30 of 40 | 30 of 40, no change |

Needs a new sealed score. These were flown on homes 2000 to 2199, so I didn't fly them:

| Where | Landed | Hard hits a trip |
|---|---|---|
| `drafts/valid_L9_draft0.02.txt` | 200 of 200 | 0.03, my guess is 0 |
| `drafts/valid_L9_draft0.05.txt`, `handoff-2026-12-22.md` | 200 of 200 | 0.56, my guess is 0 |
| `drafts/valid_L9_draft0.10.txt` | 199 of 200 | 2.29, my guess is 0.4 |
| `valid_L10.log`, `handoff-2026-12-18.md` | 46 of 200 | 0.18 |
| `gentle_L10.log`, `handoff-2026-12-18.md` | 67 of 200 | 0.01 |
| `ahead_200.txt` | 56 of 200 | 0.03 |
| `honest_200_36_6.txt` | 127 of 200 | 0.02 |
| `lidar_ahead200_36_6.txt` | 135 of 200 | 0.02 |
| `gentle_200_L9.txt`, `handoff-2026-12-18.md` | 200 of 200 | 0.00 |
| `fill_valid_L9.txt`, `numba_valid_L9.txt`, `handoff-2026-12-21.md` | 200 of 200 | 0.01 |
| `fill_valid_L10.txt` | 159 of 200 | 0.01 |
| `mapfix_valid_L9_clean.txt`, `mapfix_valid_L9_D.txt` | 200 and 141 of 200 | 0.00 |
| `messy_A`, `B`, `C` and `D` | 85, 84, 200 and 82 of 200 | 0.00 |
| `nopeople_valid_L10.txt` | 153 of 200 | 0.01 |
| `people_valid_L9.txt`, `L10`, and the `walk2_regress` and `walk3_regress` files | 196 and 150 of 200 | 0.01 |
| `walk_valid_L9.txt`, `L10` | 83 and 14 of 200 | 0.01 |
| `walk2_valid_L9.txt`, `L10` | 156 and 44 of 200 | 0.01 and 0.03 |
| `walk3_valid_L9.txt` | 195 of 200 | 0.01 |
| Level 0: `ahead_200_L0`, `gentle_200_L0`, `honest_200_36_6_L0`, `lidar_ahead200_36_6_L0` | 200 of 200 | 0.00 |
| The 80 home and 10 home tryouts: `base80`, `ahead_pad*`, `lidar_ahead80_*`, `lidar_check10_*`, `knob_off`, `main_L9_10`, `walk_off` | as saved | as saved |

The exam homes (1000 to 1099) have the same stuck spot bug: `exam_L0.log`, `exam_L9.log` (99 of 100, 0.04 hard hits) and `fill_exam_L9.txt`. I didn't fly those either.

The guesses come from the practice homes above. I did not fly the older practice logs again (`walk_practice_*`, `walk3_practice_*`, `walk4_judge_*`, `walk4_practice_L9`, `l10_practice_nofill`, `home_day/practice_20.txt`). The code has changed since they were flown.

Not touched by these bugs: the main README (it has no scores), "6 of 20" in `sim/README.md`, the lesson scores from `gate.py`, and everything in `real_body` and `brain_race`. Those use a different body that already counted only the speed into the wall.
