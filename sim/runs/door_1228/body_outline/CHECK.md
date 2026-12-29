# Second look at the door test and the new practice

28 December 2026. **ISSUES. The door claim holds. The practice has to be done again, because she turned about 5 times too slowly.** All simulator.

## The doors

| 0.71 m door, still air, base_1 | Mine, 300 trips | Theirs, 600 trips |
|---|---|---|
| Stacked | 0.860 (0.098 give or take) | 0.828 |
| Today's shape | 0.000 | 0.000 |

- My own shape search says today's shape can't get through 0.71 m, even 2 cm smaller all round.
- I followed all 300 stacked trips, 504,678 looks. She was never inside a wall. All 258 new rooms were real, with her whole body in, reached through a doorway. 163 were the hallway.
- One mistake in RESULTS.md: today's shape does fit through 0.80 m, just, if she wiggles.

## Why the practice has to be redone

The rule says she turns at 0.14 to 0.71 rad/s. In an empty hall her drawn bodies really turned at 0.024 to 0.128. Two things cause it: the power limit, and flap air numbers from the old 4 flap body. A bigger turn setting alone can't fix it, she tops out near 0.15.

I made a rough copy that turns at the drawn rate, on the same 300 trips:

| Still air | Turning too slowly | Turning as drawn |
|---|---|---|
| base_1 | 0.367 | 0.127 |
| Always forward | 0.267 | 0.080 |

So the practice scores are for the wrong body.

## What could fool us in the score

- **Still air hits.** A hard hit needs over 0.06 m/s and her top speed is 0.057. Zero hits there proves little.
- **Moving air hits.** At 0.10 m/s a Belfy who never moves had 358 in 1,200 trips. The best brain had 1,023.
- **Too few trips.** Zero hits in 1,200 still allows 2.5 in 1,000. Fly 3,000.
- **Beating "never moves" is too easy.** At 0.05 m/s, always flying forward beats it by 0.18. The line is 0.10.

## What's fine

No practice home is a score home. The outline, doors, light, knobs and air match. Forward speed is within 0.4% of the drawn top.

The finished practice also lost to the base brains in still air: 0.102 and 0.288 against 0.411 and 0.493.

Scripts: `scratchpad/door-check-1228`.
