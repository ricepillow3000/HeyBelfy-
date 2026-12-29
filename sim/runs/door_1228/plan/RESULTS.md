# Blueprint results (HB-436)

Simulator only. She has never flown. Not checked by a different helper yet.

## Test 1: which guess matters most, 28 December

1,200 trips a row, homes 45000 to 45399, one start, 2 saved brains, the OLD round 0.70 m body and 0.90 m doors. The middle body finds 1.050 and 1.039 rooms. body.json is the learner's old copy (sha1 8b396f82), from before blueprint a1b11ae1.

| Guess at its bad end | Change in rooms | Hard hits in 2,400 trips |
|---|---|---|
| Flaps fold a lot (0.5) | -0.72 | 0 |
| Room air 10 cm/s | -0.54 | 6,274 |
| Top speed 3 cm/s | -0.33 | 0 |
| Very bright light (50) | -0.25 | 0 |
| Turning 0.14 rad/s | -0.24 | 0 |
| Weak push | -0.10 | 0 |
| Low drag | -0.09 | 0 |
| Slow to spin up (16 s) | -0.06 | 0 |

Top speed 7 cm/s finds 0.22 more rooms, with 754 hard hits. A strong push finds 0.08 more.
Not over the 0.05 line: high drag, a stiff fold, fast spin up, dim light, fast turning, Wi-Fi delay, push curve, air at 1.1 cm/s.
**Sensor cone: not tested.** Every trip came out exactly the same, so this simulator doesn't seem to read the number I changed. It isn't proof that the cone doesn't matter.
One number moved at a time, so pairs of bad guesses aren't covered. All rows are in scripts/rank.txt.
