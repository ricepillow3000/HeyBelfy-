# The careful pilot: what counts as a win

Written on 23 December 2026 and pushed before any of the homes 11000 to 11599 were built or flown.

**Goal:** a simple pilot with robot vacuum habits that sees more floor than Belfy's trained brain and never hits hard.

## The test

- Homes 11000 to 11599, empty (level 0) and furnished (level 9). One trip of 3 minutes in each. Nobody has tuned on them.
- Everybody flies the same homes, the same start, the same body (`body.json`, front sensor only) and the same 0.05 m/s of room air.
- Players: the pilot (`pilot.py`, with the numbers in this commit), her brain (`real_body_brain.json`), random moves, always forward, and the earlier hand rule as it was (`rule.py` on `john/household-brain-prototype-1`).
- A hard hit is touching a wall or a box faster than 0.06 m/s, like in `score.py`.

## The win rule

With the front sensor only, in both kinds of home, the pilot must have:

1. no more hard hits than her brain on the same homes, and
2. at least 15% more floor than her brain.

If one of the four numbers misses, it is a miss. No second try on these homes.

## Also flown, but not part of the win

- Her push, drag and turning drawn from the guess ranges in `body.json`, a new body each trip.
- A broken reading (0) 1 time in 100.
- Both at once.
- Front and left sensor.

## What I saw while tuning (homes 10000 to 10199, 10 starts each)

| Player | Empty, floor and hard hits in 1,000 trips | Furnished, floor and hard hits in 1,000 trips |
|---|---|---|
| Her brain | 6.34 m2, 0.5 | 3.94 m2, 0 |
| Earlier hand rule (5 of the 10 starts) | 11.00 m2, 48 | 5.97 m2, 144 |
| The pilot | 7.75 m2, 1 | 4.63 m2, 1 |

My honest guess before the test: the floor part passes, by little in furnished homes. The hard hit part is a coin toss, because one unlucky hit where her brain has none is a miss.

Homes 2000 to 2199 stay sealed. This test never builds or flies them.

## What happened (added after the test)

**The floor part is a real win. The hard hit part was luck.** With the front sensor only, the pilot saw 21% more floor than her brain in empty homes and 19% more in furnished ones. Neither of them hit hard in these 1,200 trips.

Then a second helper flew the same homes 24 more times with new dice for the pilot. The floor part passed 24 of 24 times. The whole rule passed only 4 of 24, because the pilot hits hard about once in 330 furnished trips and her brain didn't hit at all.

The pilot's dice were also a copy of the home's dice. They have their own now, so the first table below can't be repeated number for number from this code. These can, with `python pilot_race.py 18000 18599 middle pilot` (then `brain` and `random`), on homes nobody had flown:

| | Empty: floor m2 | hard hits | Furnished: floor m2 | hard hits |
|---|---|---|---|---|
| The pilot | 7.71 ±0.13 | 1 | 4.75 ±0.14 | 2 |
| Her brain | 6.25 ±0.14 | 0 | 4.09 ±0.12 | 0 |
| Random moves | 5.94 ±0.13 | 0 | 4.00 ±0.12 | 0 |

That is 23% and 16% more floor than her brain, for 3 hard hits in 1,200 trips. By the rule at the top, this run is a miss.

600 homes of each kind, one trip each. Hard hits are the total. The rest is the average for one trip, and ± is the 95% range. A soft touch is a tenth of a second of touching something at 0.06 m/s or slower.

| | Empty: floor m2 | hard hits | soft touches | flapping | Furnished: floor m2 | hard hits | soft touches | flapping |
|---|---|---|---|---|---|---|---|---|
| The pilot | 7.72 ±0.13 | 0 | 37 | 70% | 4.76 ±0.14 | 0 | 137 | 82% |
| Her brain | 6.41 ±0.14 | 0 | 47 | 39% | 4.00 ±0.12 | 0 | 129 | 44% |
| Random moves | 6.06 ±0.13 | 1 | 79 | 80% | 3.91 ±0.12 | 4 | 180 | 80% |
| Always forward | 9.59 ±0.17 | 417 | 39 | 100% | 5.56 ±0.16 | 283 | 101 | 100% |
| Earlier hand rule | 10.94 ±0.15 | 36 | 72 | 100% | 6.02 ±0.17 | 69 | 144 | 100% |

With changes to her body or sensors, not part of the win:

| Change and player | Empty: floor m2 | hard hits | soft touches | flapping | Furnished: floor m2 | hard hits | soft touches | flapping |
|---|---|---|---|---|---|---|---|---|
| Guessed push, drag and turning: the pilot | 8.08 ±0.18 | 11 | 43 | 73% | 4.85 ±0.15 | 37 | 143 | 83% |
| Guessed push, drag and turning: her brain | 6.59 ±0.15 | 6 | 54 | 38% | 4.10 ±0.13 | 14 | 159 | 44% |
| Guessed push, drag and turning: earlier hand rule | 10.30 ±0.18 | 83 | 63 | 100% | 5.91 ±0.18 | 137 | 152 | 100% |
| 1 bad reading in 100: the pilot | 7.34 ±0.13 | 1 | 32 | 73% | 4.43 ±0.13 | 1 | 152 | 85% |
| 1 bad reading in 100: her brain | 6.44 ±0.14 | 0 | 31 | 42% | 4.08 ±0.12 | 0 | 130 | 45% |
| 1 bad reading in 100: earlier hand rule | 8.68 ±0.15 | 14 | 31 | 100% | 5.01 ±0.15 | 14 | 146 | 100% |
| Both at once: the pilot | 7.79 ±0.17 | 10 | 36 | 76% | 4.64 ±0.14 | 65 | 164 | 86% |
| Both at once: her brain | 6.67 ±0.15 | 7 | 35 | 41% | 4.15 ±0.13 | 12 | 160 | 45% |
| Both at once: earlier hand rule | 8.73 ±0.18 | 48 | 42 | 100% | 5.16 ±0.16 | 90 | 159 | 100% |
| Front and left sensor: the pilot | 7.69 ±0.13 | 0 | 31 | 70% | 4.37 ±0.13 | 2 | 148 | 88% |
| Front and left sensor: her brain | 7.15 ±0.16 | 7 | 137 | 50% | 4.55 ±0.14 | 9 | 219 | 48% |
| Front and left sensor: earlier hand rule | 10.83 ±0.15 | 18 | 46 | 100% | 5.71 ±0.17 | 22 | 155 | 100% |

**Where it is not safe yet.** If her real push is far from my guess, the pilot hits hard more often than her brain. When the pilot was told her true push, its hits fell from 48 to 7. Telling it her true drag didn't help (53). So measure the push first, before it flies near anything that matters.

**A left sensor does not help it.** With front and left, her brain sees more floor in furnished homes (4.55 m2 against 4.37), but hits hard more often (16 times against 2 over both kinds of home). I tuned the pilot for the front sensor only.

**The smallest hit I can repeat:** practice home 10102 with trip seed 2010102, an empty room of 5 by 4 m. After 106 seconds the air pushes her backward into a wall at 0.068 m/s while she turns. She has no sensor behind her, so she can't know. Empty practice homes gave 2 hits in 2,200 trips.

**Which vacuum ideas helped** (hits in 2,000 trips on the tuning homes, empty and furnished, when I took one idea out of the finished pilot):

| Idea | With it | Without it |
|---|---|---|
| Fly slow, so a surprise touch is soft | 2 and 2 | 36 and 119 |
| Brake to a stop before turning | 2 and 2 | 14 and 18 |
| Turn early, 1.6 m from a wall and not 0.9 m | 2 and 2 | 8 and 10 |
| Let go of the controls when she drifts back near a wall | 2 and 2 | 5 and 6 |
| Extra random turn | 2 and 2 | 2 and 5 |
| Pick a new side at random | 2 and 2 | 1 and 5 |

The last three are small enough to be luck. Turning longer after many walls, guessing the room's air and correcting her speed guess from the sensor did not help, so they are out. Following a wall needs a side sensor, so I did not try it.

A fast copy of her body flew these trips. The real body code flew 440 of them again, and every one came out the same. All the lines are in `pilot_results.txt`.
