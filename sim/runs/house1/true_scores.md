# Belfy's true scores

**These are scores for the house simulator's body, which stops far quicker than a balloon can. They are not scores for the real Belfy.**

Slowing from 0.30 to 0.08 m/s takes the house body 0.1 s with her slow-down rule (0.3 s pushing backward), and the true to chip body (3ac3a73) 22.5 s flapping backward.

Those times are measured in the two simulators. The chip body is built from guesses in `body.json`, and nobody has timed the real Belfy. 0.30 is also faster than the chip body can fly by itself. Her top speed there is 0.081 m/s, and slowing to a quarter of it takes 23.4 s, against 0.3 s for the house body from its own top speed. With no push at all, 0.30 to 0.08 takes 1.3 s in the house and 31.5 s in the chip body. Over 40 chip bodies drawn from the guessed ranges, flapping backward took 14 to 35 s.

Scored 23 December 2026. Old code is commit 2d29b5e. New code is this change. Both flew the same practice homes, from 10000 up, with the brain `house_safe_seed0.zip`. No sealed home (2000 to 2199) was flown for these scores.

## Levels 7 to 10 got worse in the flight log

The flight log (`fly_log.py`) flies her without her map or her slow-down rule. 40 homes a level. "True" is the old flight counted with the new rule.

| Level | Landed, old | Landed, new | 95% range | Hard hits, old | Old flights, true | Hard hits, new | Slides, new | True hard hits a minute, old | New |
|---|---|---|---|---|---|---|---|---|---|
| 7 | 30 | 31 | 62 to 88% | 51 | 32 | 61 | 49 | 1.50 | 2.49 |
| 8 | 25 | 22 | 40 to 69% | 74 | 50 | 84 | 55 | 1.60 | 1.45 |
| 9 | 8 | 5 | 5 to 26% | 47 | 27 | 76 | 96 | 0.65 | 0.68 |
| 10 | 0 | 0 | 0 to 9% | 54 | 36 | 171 | 188 | 0.81 | 1.05 |

True hard hits went up on all 4 levels, in 90 homes, and went down in 16. On levels 8, 9 and 10 her old clock cut trips short. Now they run 1.9, 2.7 and 3.7 times longer, and that explains most of the extra hits. Level 7 trips are only 1.1 times longer, and she still hits more there (more hits in 18 homes, fewer in 5). I don't know why.

The landing changes on these 4 levels could be luck. On level 8 she won 4 homes and lost 7, and a coin does that or worse 55 times in 100.

## The other levels

| Level | Landed, old | Landed, new | 95% range | Hard hits, old | Old flights, true | Hard hits, new | Slides, new | True hard hits a minute, old | New |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 31 | 39 | 87 to 100% | 0 | 0 | 0 | 0 | 0.00 | 0.00 |
| 1 and 2 | 34 | 38 | 83 to 99% | 3 | 2 | 0 | 1 | 0.11 | 0.00 |
| 3 and 4 | 29 | 32 | 65 to 90% | 25 | 14 | 24 | 11 | 0.65 | 1.10 |
| 5 | 31 | 34 | 71 to 93% | 19 | 11 | 15 | 12 | 0.57 | 0.77 |
| 6 | 30 | 37 | 80 to 97% | 9 | 6 | 4 | 6 | 0.30 | 0.24 |

Levels 3 to 5 also have more true hard hits than before, but that could be luck (level 3 is up in 8 homes and down in 4). Landing went up most on levels 0 and 6. Luck alone would do each of those about 2 times in 100.

## What was wrong

1. Every trip was set up in a little 4 x 4 m practice room first, then moved into its home. Three things from that room came along: the clock, the memory of where the nest is, and the spot her stuck count starts from. In homes 10000 to 10039 the flight log had the wrong clock in 40 of 40, the wrong nest memory in 27 of 40 and the wrong stuck spot in 40 of 40, on every level. The scored trips (`split.py`) only had the wrong stuck spot.
2. A touch was called a hard hit by her whole speed one look before it, so slides and slow touches counted too. Now only the speed into the wall at the touch counts, and the limit is still 0.12 m/s.

A slide is a new touch at over 0.12 m/s that isn't a hard hit. It still rubs the wall, so it has its own column now.

## The scored trips (`split.py`, `drafts.py`), with her map and slow-down rule

| What | Level | Homes | Landed, old | Landed, new | 95% range | Hard hits, old | Old flights, true | Hard hits, new | With weaker brakes | Slides, new | Landings that touched something |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Empty house | 0 | 40 | 40 | 40 | 91 to 100% | 0 | 0 | 0 | not flown | 0 | 0 of 40 |
| Empty house | 9 | 40 | 40 | 40 | 91 to 100% | 0 | 0 | 0 | not flown | 24 | 37 of 40 |
| Empty house | 10 | 40 | 30 | 30 | 60 to 86% | 1 | 0 | 0 | not flown | 144 | 30 of 30 |
| People standing | 9 | 40 | 40 | 40 | 91 to 100% | 2 | 0 | 0 | not flown | 27 | 39 of 40 |
| People standing | 10 | 20 | 17 | 17 | 64 to 95% | 1 | 0 | 0 | not flown | 63 | 17 of 17 |
| People walking | 9 | 40 | 40 | 40 | 91 to 100% | 0 | 0 | 0 | not flown | 30 | 38 of 40 |
| People walking | 10 | 20 | 10 | 8 | 22 to 61% | 1 | 0 | 0 | not flown | 64 | 8 of 8 |
| Air moving 0.02 m/s | 9 | 40 | 40 | 40 | 91 to 100% | 2 | 0 | 0 | not flown | 56 | 37 of 40 |
| Air moving 0.05 m/s | 9 | 40 | 39 | 39 | 87 to 100% | 30 | 0 | 0 | 0 to 3 | 142 | 39 of 39 |
| Air moving 0.10 m/s | 9 | 40 | 39 | 39 | 87 to 100% | 101 | 16 | 18 | 26 | 300 | 39 of 39 |
| Sight 3 cm off | 9 | 20 | 18 | 18 | 70 to 97% | 0 | 0 | 0 | not flown | 1 | 18 of 18 |
| Sight 6 cm off | 9 | 20 | 10 | 10 | 30 to 70% | 0 | 0 | 0 | not flown | 2 | 10 of 10 |
| 1 in 10 looks missing | 9 | 20 | 20 | 20 | 84 to 100% | 0 | 0 | 0 | not flown | 14 | 18 of 20 |
| 6 cm off and 1 in 10 missing | 9 | 40 | 30 | 30 | 60 to 86% | 0 | 0 | 0 | not flown | 4 | 29 of 30 |
| Real apartment site210 | - | 20 | 17 | 17 | 64 to 95% | 0 | 0 | 0 | not flown | 16 | not saved |
| Real apartment site85 | - | 20 | 20 | 20 | 84 to 100% | 0 | 0 | 0 | not flown | 19 | not saved |

**Don't quote "0 hard hits" yet.** In the house simulator her slow-down rule can cut her speed by up to 0.26 m/s in one look, and her fins and drag can only do about 0.09. Another helper flew the same 40 homes again with weaker brakes. In 0.05 m/s air she had 0 hard hits when the rule could change her speed by 0.12 m/s a look, and 3 when it could change it by 0.06. In 0.10 m/s air she had 26 with 0.12. She landed 39, 40 and 37 of 40. I counted those again from the saved flights. Even the weaker brakes are much stronger than a balloon's.

The 95% range is where her true landing rate can still be after this few homes. 10 against 8 of 20 is too few to say she got worse.

## What the hard hit rule still misses

These are known limits of the rule at `belfy_env.py`, line 429. It looks at one new touch at a time, and only at the speed into it. I tried each one and fixed none of them.

| What happens | What the rule says |
|---|---|
| She flies into a room corner at 0.177 m/s, and each wall takes 0.113 | Two soft touches, though the corner stops her whole speed |
| She clips a furniture corner at 0.29 m/s, and it takes 0.093 | A slide |
| She grazes a flat wall at 0.29 m/s, at 24 degrees, and it takes 0.106 | A slide |
| She bumps a wall again while she's still against it | Only the first bump counts |
| A person who already touches her walks into her at 0.5 m/s | Not a hit, because the touch isn't new |

## The 30 hard hits that became 0

These are the 30 the old code counted in 0.05 m/s air, in 21 of the 40 homes. 14 were fast slides and 16 were slow touches. None went into the wall faster than 0.084 m/s, and the limit is 0.12.

It isn't proof for the real Belfy. Her slow-down rule brakes her right before a touch, in one look. In home 10034 she went from 0.303 to 0.078 m/s in 0.1 s. One look earlier, 2 of the 30 were heading into the wall at over 0.12 m/s. A real balloon brakes far slower the whole way in, so I can't say how many of the 30 would be hard for her.

| Home | Step | Head on, m/s | Whole speed, m/s | Kind | Seconds on the wall | Cm slid | Head on one look before |
|---|---|---|---|---|---|---|---|
| 10000 | 173 | 0.084 | 0.262 | fast slide | 0.4 | 8 | 0.072 |
| 10000 | 447 | 0.057 | 0.316 | fast slide | 0.1 | 0 | 0.030 |
| 10001 | 140 | 0.052 | 0.062 | slow touch | 0.5 | 6 | 0.084 |
| 10001 | 214 | 0.054 | 0.084 | slow touch | 0.2 | 1 | 0.059 |
| 10002 | 442 | 0.054 | 0.167 | fast slide | 0.4 | 5 | 0.054 |
| 10003 | 54 | 0.073 | 0.278 | fast slide | 0.3 | 5 | 0.064 |
| 10007 | 126 | 0.056 | 0.272 | fast slide | 0.1 | 0 | 0.057 |
| 10009 | 182 | 0.054 | 0.200 | fast slide | 0.2 | 2 | 0.056 |
| 10009 | 238 | 0.053 | 0.109 | slow touch | 0.5 | 8 | 0.059 |
| 10010 | 557 | 0.058 | 0.088 | slow touch | 1.4 | 34 | 0.064 |
| 10013 | 445 | 0.061 | 0.186 | fast slide | 0.2 | 2 | 0.062 |
| 10013 | 573 | 0.061 | 0.264 | fast slide | 0.2 | 3 | 0.057 |
| 10013 | 625 | 0.057 | 0.098 | slow touch | 0.4 | 5 | 0.057 |
| 10017 | 93 | 0.052 | 0.062 | slow touch | 1.3 | 23 | 0.059 |
| 10018 | 83 | 0.073 | 0.097 | slow touch | 0.5 | 7 | 0.139 |
| 10018 | 369 | 0.060 | 0.193 | fast slide | 1.2 | 31 | 0.014 |
| 10021 | 334 | 0.052 | 0.075 | slow touch | 0.2 | 0 | 0.057 |
| 10021 | 530 | 0.063 | 0.077 | slow touch | 0.6 | 9 | 0.107 |
| 10023 | 160 | 0.054 | 0.093 | slow touch | 0.6 | 10 | 0.075 |
| 10025 | 349 | 0.052 | 0.259 | fast slide | 0.2 | 3 | 0.046 |
| 10030 | 63 | 0.052 | 0.231 | fast slide | 0.2 | 2 | 0.054 |
| 10031 | 27 | 0.058 | 0.234 | fast slide | 0.4 | 8 | 0.061 |
| 10032 | 334 | 0.060 | 0.066 | slow touch | 0.7 | 8 | 0.055 |
| 10032 | 865 | 0.058 | 0.106 | slow touch | 0.7 | 6 | 0.028 |
| 10033 | 76 | 0.055 | 0.305 | fast slide | 0.1 | 0 | 0.043 |
| 10033 | 282 | 0.055 | 0.106 | slow touch | 1.3 | 27 | 0.060 |
| 10034 | 28 | 0.064 | 0.078 | slow touch | 1.0 | 16 | 0.128 |
| 10035 | 609 | 0.060 | 0.073 | slow touch | 1.0 | 19 | 0.065 |
| 10036 | 211 | 0.062 | 0.232 | fast slide | 0.2 | 2 | 0.027 |
| 10039 | 19 | 0.070 | 0.098 | slow touch | 0.5 | 7 | 0.077 |

## Would these scores mislead an outside reader?

Yes, in 3 ways. I changed no score's meaning.

1. "Landed 40 of 40" hides the touching. In the empty level 9 homes 37 of those 40 landings touched something. The Habitat contest [turned sliding off](https://aihabitat.org/challenge/2020/), because robots [learned to cheat by sliding along walls](https://ar5iv.labs.arxiv.org/html/1912.06321), which doesn't work in real rooms, and a newer paper [counts landings with a touch on their own](https://arxiv.org/html/2610.14682).
2. We don't say how direct her way was. The field uses [SPL](https://ar5iv.labs.arxiv.org/html/2006.13171), where 1 is the shortest way every time and a miss is 0. I worked hers out from the saved paths: 0.98 in empty level 0 homes, 0.66 on level 9 and 0.32 on level 10. She also gets a 36 ray sight and her exact spot, which the first real Belfy won't have. And she lands by being near the nest and slow, while the field makes the robot say it has arrived.
3. We printed no ranges until now. 40 of 40 still allows a true rate of 91%, and 0 hard hits in 40 trips still allows about 7 in 100 trips. The field [gives a range with every rate](https://arxiv.org/html/2405.05439v2).

## Where the wrong 0.56 is published

The 0.56 hard hits a trip came from sealed homes, so the true number needs a new sealed flight. The plan for it is the last line of `PREREG.md`, and it waits for a yes.

| Where | Marked as wrong? |
|---|---|
| `sim/runs/handoff-2026-12-22.md`, line 11 | Yes |
| `sim/runs/drafts/valid_L9_draft0.05.txt`, line 203 | Yes |
| The notes of PR 189 | No, not mine to change |
| Vault, `90-System/agent_dashboard.md`, line 135 | No, not mine to change |
| Vault, `90-System/Memory-Bridge.md`, line 1339 | No, not mine to change |

## Published numbers that need to change

I changed none of these numbers. The 0.56 is still there, marked as wrong.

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
