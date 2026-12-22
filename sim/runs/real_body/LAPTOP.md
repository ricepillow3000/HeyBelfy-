# Flying this brain on the real Belfy

The brain is `real_body_brain.json` in this folder. `robot/brain.py` already loads it as is: it says `look` 10 and `n_stack` 4, and `Brain` keeps her last 4 looks by itself, oldest first, like training did.

## What the laptop side has to change

These steps are for `hardware/prototype-1/laptop/sim_brain.py`. Nothing in `hardware/` was changed here.

1. Load `sim/runs/real_body/real_body_brain.json`, not `sim/godot/brain/belfy_brain.json`.
2. Drop the pretend room: `BlankRoomEnv`, `mix()` and the pretend Belfy drawing. The old brain needed them. This one doesn't.
3. Every 0.3 s (`tick_s` in the brain file), read `/status` and make her look with `status_look(status, last_move, last_status)` from `sim/runs/real_body/real_body.py`. Put that folder on `sys.path` next to `robot` and `sim/python`. `last_move` and `last_status` are `None` before her first move.
4. Pick with `brain.pick(brain.observe(look))`. Send move 0 as `stop`, and 1 to 4 as `forward`, `back`, `left`, `right` at the firmware's default power 0.6. Keep the move and this status for the next tick.
5. Sending every 0.3 s keeps her inside PR 185's 0.5 s rule. If a tick runs late, she stops by herself.

`status_look` gives 10 numbers: front and left reading (meters / 4, past 3 m reads 1, a sensor that isn't ok reads 0 like a wall), how much each changed since the last tick (per 10 cm, -1 to 1), her last move as 5 zeros and ones, and bump (1 when a reading is under 5 cm).

## What the sim already copies from the body

- PR 185's reflex sits under the brain: under 45 cm she backs off for 1.2 s, under 90 cm forward drops to 30% and she steers right, power ramps at 1.5 a second. `stop` turns the reflex off, like the firmware's idle.
- The slow balloon from PR 186's middle numbers. Training drew a new body each trip from its ranges.
- Coasting (`stop`) is free and every flapping move costs a little, because flapping drains the battery about 4 times faster (PR 187).
- Room air: a slow wandering draft of up to 0.05 m/s (PR 189). It was judged with 0.05 m/s. Still fly with the AC, heat and fans off.

## Check these on the body, the sim can't

- The sim puts both sensors on her skin pointing straight out from her middle: one ahead, one 45 degrees to her left (`TOF_ANGLED_SIDE = -1`).
- Flaps stick out 10 to 17 cm past the balloon. The sim leaves them out.
- Broken readings (the firmware's 0) and Wi-Fi delay aren't in the sim.
- She has no sensor behind her, so `back` and the reflex's backing up are blind.
