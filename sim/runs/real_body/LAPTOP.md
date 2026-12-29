# Flying this brain on the real Belfy

The brain is `real_body_brain.json` in this folder. `robot/brain.py` already loads it as is. The file says `look` 10 and `n_stack` 4, and `Brain` keeps her last 4 looks by itself, oldest first, like training did.

## What the laptop side has to change

These steps are for `hardware/prototype-1/laptop/sim_brain.py`. Nothing in `hardware/` was changed here.

1. Load `sim/runs/real_body/real_body_brain.json`, not `sim/godot/brain/belfy_brain.json`.
2. Drop the pretend room, which is `BlankRoomEnv`, `mix()` and the pretend Belfy drawing. The old brain needed them. This one doesn't.
3. Every 0.3 s, read `/status` and make her look with `status_look(status, last_move, last_status)` from `sim/runs/real_body/real_body.py`. The brain file stores the 0.3 s as `tick_s`. Put that folder on `sys.path` next to `robot` and `sim/python`. `last_move` and `last_status` are `None` before her first move.
4. Pick with `brain.pick(brain.observe(look))`. Send move 0 as `stop`, and 1 to 4 as `forward`, `back`, `left`, `right` at the firmware's default power of 0.6. Keep the move and this status for the next tick.
5. Sending every 0.3 s keeps her inside PR 185's 0.5 s rule. If a tick runs late, she stops by herself.
6. If `tof_ok` is 0 for her front sensor, send `stop` and don't fly. The same goes for her left one, unless you start `sim_brain.py` with `--one-eye`. Then she flies on the front one alone (one eye: 0 hard hits in 400 trips, `one_eye/valid_one_eye.txt`). Never use it with two sensors on her. If their SHUT wires are missing, the board looks just the same and her front distance is wrong. If a left one that worked stops, she stops too, with or without `--one-eye`.
7. This needs PR 185's firmware. Main's older firmware reads a touching wall as open space.

`status_look` gives 10 numbers:

- front and left reading in meters divided by 4. Past 3 m reads 1. A front sensor that isn't ok reads 0, like a wall. A left sensor that isn't ok reads 1, nothing there, the way her reflex treats the 9999 a missing one sends (HB-391).
- how much each reading changed since the last tick, per 10 cm, from -1 to 1
- her last move as 5 zeros and ones
- bump, which is 1 when a reading is under 5 cm

## What the sim already copies from the body

- PR 185's reflex runs under the brain. Under 45 cm she backs off for 1.2 s. Under 90 cm forward power drops to 30% and she steers right. Power ramps at 1.5 a second. `stop` turns the reflex off, like the firmware's idle.
- This brain learned on the 36 inch body, PR 186's middle numbers with a 0.35 m radius. Training drew a new body each trip from PR 186's ranges.
- The sim flies one 36 inch balloon from `body.json` again, the size this brain learned on. With two eyes it still missed the bar of no hard hits: 5 in 200 trips on level 0 and 2 on level 9, and on level 9 it saw a little less floor than the bar (4.22 m2, the bar is 4.30). The score is in `valid_36in.txt` (two eyes). It was flown on PR 210's body, which lifted 73 g. `body.json` says 70 g now. Lift is the only flight setting that changed. The sim only uses lift to check that she isn't too heavy to fly, and she isn't on either body. Both flew 40 practice trips exactly the same. We tried two 28 inch balloons, but they lift about 52 g and she should weigh about 52 g. A short brain for them hit things hard 68 times in 200 trips on level 0 and 62 on level 9 (`valid_twin28.txt`, two eyes). A short one balloon 28 inch brain missed too, in `valid_28in.txt` (two eyes).
- Every score in this folder from before HB-391 is two eyes, `valid_judged.txt` too: the sim gave her a left eye her real board doesn't have. Now `score.py` flies the eyes `body.json` says she has, so today that's one eye.
- Coasting with `stop` is free. Every flapping move costs a little, because flapping drains the battery about 4 times faster (PR 187).
- Every move costs a little for each bit of speed over 0.06 m/s, so she stays slow enough that a bump is soft.
- Room air is a slow wandering draft of up to 0.05 m/s (PR 189). The judge used 0.05 m/s. Still fly with the AC, heat and fans off.

## Check these on the body, the sim can't

- The sim puts both sensors on her balloon's skin, pointing straight out from its middle. One points ahead and one points 28 degrees to her left (`TOF_ANGLED_SIDE = -1`), where MJ drew it. Don't tape it past 31, or her own flap swings into its view.
- Today's saved brain learned with that sensor at 45 degrees, not 28. It needs new training or a new check at 28 before it flies her.
- Nobody has tested a 36 inch balloon yet. Qualatex says 66 g of lift. The math says 70 g, with the foil weight that matches the lift we weighed on two 28 inch balloons. When ours is measured, put the real number in `lift_g` in `body.json`, mark it `MEASURED` and name its `progress/` page in `source`.
- Flaps stick out 10 to 17 cm past the balloon. The sim leaves them out.
- The sim has no broken readings, which the firmware sends as 0, and no Wi-Fi delay.
- She has no sensor behind her, so `back` and the reflex's backing up are blind.
