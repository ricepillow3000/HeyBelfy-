# Which Belfy fits a bedroom door?

28 December 2026. Only the lift of the two 28 inch balloons was measured. The rest is sums from `shapes.py`.

**Put the two 28 inch balloons on top of each other, with 2 big flippers hanging under the belly.** On paper that passes every line of test 4. Two in a line fits the door but weighs too much.

![Today's plan and the pick](shapes.png)

A pass needs 0.61 m wide or less, 3 g to spare with heavy parts, and 5 cm/s at 60% power, her normal setting.

| Shape | Wide/long/high, m | Lift g | Weight g | Spare g | cm/s at 60% | Turn, rad/s | Motors | Misses |
|---|---|---|---|---|---|---|---|---|
| Today, 36 inch | 0.90/0.81/0.42 | 66-70 | 53-63 | 3.5-17 | 2.5 (1.5-4.2) | 0.09 | 4 | 29 cm, 2.5 cm/s |
| 36 inch on edge | 0.61/0.93/0.70 | 66-70 | 53-63 | 3.5-17 | 2.5 (1.5-4.2) | 0.08 | 4 | 3 mm, 2.5 cm/s |
| Line, 2 flippers | 0.54/1.08/0.48 | 52 | 40-50 | 2.6-12 | 1.8 (0.8-3.4) | 0.05 | 2 | 0.4 g, 3.2 cm/s |
| Line, 4 flippers | 0.54/1.08/0.48 | 52 | 55-69 | **-16 to -3** | 2.5 (1.3-3.7) | 0.08 | 4 | 19 g, 2.5 cm/s |
| Line, 2 big flippers | 0.54/1.08/0.55 | 52 | 41-51 | 1.0-11 | 6.6 (3.8-9.2) | 0.21 | 2 | 2 g |
| Line, loose hind flippers | 0.54/1.30/0.32 | 52 | 41-49 | 2.9-12 | not done | not done | 2 | **can't back up**, 0.1 g |
| Stacked, 2 flippers | 0.54/0.54/0.83 | 52 | 38-45 | 7.1-15 | 1.5 (0.8-3.0) | 0.22 | 2 | 3.5 cm/s |
| **Stacked, 2 big flippers** | **0.54/0.54/0.88** | **52** | **39-47** | **5.3-13** | **6.0 (3.8-8.7)** | **0.63** | **2** | **nothing** |

All but the hind flippers can back up. All hang right side up, level once the battery or clay is in the right spot. At full power, today's plan does 5.1 and the pick 12.

Propellers are John's call. `body/PLAN.md` works out 26 to 50 cm/s for the line, 7 to 17 g to spare.

## Why stacked wins

- No rod and less wire make her lighter, and a round body turns in place.
- The weight is at the bottom, so she stands up by herself. The flaps rock her about 1 degree.

**To build it.** John has both balloons. The 36 inch shapes need one he doesn't own. The pick still needs fresh helium and 2 motors, plus the battery, booster, film and rod already on the list.

**Flippers.** 22 cm long, 15 cm wide, 12 cm each side of the belly's middle, swinging front to back.

**Her chip.** Change `POWER_SHARE` from 0.35 to 0.25, and set "center" to straight down. The hind flippers need `flippers.patch`. The other shapes need no new code.

**Close second.** On edge with that same chip change does 5.0 cm/s and misses by 3 mm.

## Real blimps

I found none with paddles hanging below.

- [Flappy](https://arxiv.org/html/2310.10853v2) has two balloons, thin rods and side wings. Measured: 1.1 m/s.
- [RGBlimp](https://arxiv.org/html/2306.04079v3) carries its propellers under the balloon and cruises at about 1 m/s.
- [ArduPilot's blimp](https://ardupilot.org/blimp/docs/building-a-blimp.html) flaps 4 fins. No speed given.

## Not proven

- **Weight.** All her wire has to stay under 6.8 g. I count 4 m, against 10 m today. With today's 11.5 g she's too heavy to float.
- **Helium.** It may leak 0.5 to 1 g a day, so she drops under 3 g to spare in 2 to 5 days.
- **Speed.** Nobody has measured these flaps, or flapping this close to a belly. Air in lived-in rooms moves at 4 to 10 cm/s and can still beat her.
- **Turning.** Probably slower than 0.63. With 10 times the spin drag it's 0.26.
- **The tape joint.** The top balloon could lean or peel.
- **Her brain.** It has never practised in this body, and her nose can't see what the top balloon might hit.

## Test it now

1. Measure your narrowest open door. It needs 64 cm or more.
2. Cut a 54 cm cardboard circle. Tape two 22 x 15 cm cards under it, hanging down, 12 cm each side of the middle.
3. Carry it level through the door and swing the cards front to back. Nothing should touch.
4. If the balloons still float, tape one on top of the other with 3 strips. Add a string, tape coins under the belly and tip her. She should stand back up.
5. Hang a cup and add coins until she hovers. Weigh the cup, coins, tape and string. You want 50 g or more.
