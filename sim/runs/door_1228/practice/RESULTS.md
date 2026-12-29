# Practice in the stacked body (HB-436), 28 December

Simulator only. She has never flown. Pass lines are in ../blueprint-1228/RULE.md, each written before its scores. New rooms in a 10 minute trip, 0.71 m doors, 1,200 trips, homes 45000 to 45399, bodies drawn anew each trip.

**Nothing passes yet. Still air practice is the first that helps.**

| Corrected body (measured-drag/) | 0 m/s | 0.03 m/s | hard hits at 0.03 |
|---|---|---|---|
| base_1 | 0.181 | 0.182 | 36 |
| base_2 | 0.186 | 0.163 | 47 |
| calm_1 | 0.338 | 0.289 | 81 |
| calm_2 | 0.346 | 0.266 | 92 |
| door_1 | 0.046 |  |  |
| door_2 | 0.028 |  |  |
| forward | 0.186 | 0.195 | 123 |
| gentle_1 | 0.270 | 0.242 | 113 |
| gentle_2 | 0.260 | 0.223 | 46 |
| map | 1.954 | 1.897 | 112 |
| never | 0.000 | 0.075 | 0 |

`door` practised in air up to 0.10 m/s, `calm` in still air, `gentle` in air up to 0.03. base_1 and base_2 practised in the old body.

Mistakes found on the way:
1. Turning was 66 to 92% too slow (this folder's first scores). Fixed in fixed-turning/.
2. She took about 77 s to get going. Measured drag on a blimp her size gives about 10 s. Fixed in measured-drag/. The older 36 inch scores used the same kind of drag guess, so they need flying again.
3. Air of 0.10 m/s is faster than she flies. Hits there aren't hers to avoid, so practice in it taught her to do less.

Not proven: her real drag, push and turning, the drag check by a different helper, a last score on homes 47100 to 47499.
