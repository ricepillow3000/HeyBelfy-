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
