# How moving air pushes a floating Belfy

I wrote this rule and its known answers on 24 December 2026, before the code.

## The rule

Her speed-up = the air's own speed-up + drag + her flaps.

- **The air's own speed-up** means: follow the air around her for a moment, and see how much its speed changes. It's averaged over her whole body, because the air pushes on all of her.
- It's 1 to 1. She floats, so she weighs the same as the air she pushes aside. The extra air she drags along counts the same on both sides, so her size and weight cancel out.
- **Drag** stays as it is now, but it uses the wind averaged over her body.

This is worked out from papers, not measured on her. The rule is equation 1.4 in [Calzavarini and others, 2009](https://ar5iv.labs.arxiv.org/html/0811.4410), for something as heavy as the air it moves. They follow the air, not the floating thing, because of [Auton, Hunt and Prud'homme, 1988](https://doi.org/10.1017/S0022112088003246). I could only read the short summary of that one. [Later simulations of a solid ball](https://www.ideals.illinois.edu/items/120554) say this part holds in thicker, stickier flows too.

Today's simulator only has the drag. At 1,200 places where she fits, in 5 cm/s air, the missing push is about 6 mm/s2 and the drag on a standing Belfy is about 1.

Is the wind at her middle good enough? No. It gets the wind wrong by 22% and the push by 55%. Eight points around her edge get them to 0.4% and 9%, because the push on a whole body can be added up from its edge (Gauss). Nobody has measured her pillow shape, and that alone changes the push by 8%.

## Known answers

1. No drag, and air that speeds up evenly everywhere: she keeps up with it exactly.
2. Still air: every number stays the same.
3. No drag, air that flows at a wall and turns aside, and she starts standing still. The air slows down as it gets near the wall, so it pushes her away from there: her distance from the middle line grows like cosh(k t), where k is how fast the flow spreads. A rule that follows her, not the air, gives no push at all.
4. No drag, air that spins like a plate, and she starts at the air's speed: she goes round in the same circle.
5. The slow and the fast simulator fly the same with the new air on.
6. The new air off: every old flight is the same, number for number.

## Left out

- **Sideways lift** in air that's faster on one side of her. For a solid ball it's small, and it even changes direction at higher speeds, so I can't defend a number.
- **How she changes the air.** She's nearly as wide as a door, so in a doorway she blocks the air that should carry her. Close to a wall the rule is a guess.
- **Being turned round** by air that swirls, and air that moves up or down.

## Half done, what's left (24 December 2026, 3 in the morning)

Done: `real_air=True` on both simulators plugs in `home_air.py` and carries her with the rule above. It's off unless asked for. The known answers above hold in both simulators, both fly the same in this air on 32 trips of 90 s, and with it off, 0 of 1,200 old flights changed. A move takes about 17 microseconds, not 14.

Left, in this order:

1. **Why do two step sizes end apart?** The air is looked up once every 0.3 s. Looking every 0.1 s, a Belfy who never moves for 3 minutes ended under 3 cm away in 5 of 12 homes, but 0.26 to 3.2 m away in the other 7. It could be real (tiny changes grow in turning air) or a step that's too long. Until we know, no room score in this air counts. `python sim/runs/real_body/air_step_check.py` prints it. Next: compare the averages over a few hundred homes, not trip by trip.
2. **Are the hard hits real?** At 10 cm/s a Belfy who never moves got 571 in 200 trips with only the drag. Write down her speed into the wall and the air's at each touch. My guess, not checked: with only the drag she can't slow down in time, and air slowing down at a wall should push her back. Our hard line is 6 cm/s into the wall (`GENTLE` in `real_body.py`), not 12. The 12 is in the older `belfy_env.py`.
3. **One switch for sliding along walls**: free, as now, or none. Fly both for always forward, random and never moves, and see if the order changes. Nobody has measured foil on a wall.
4. **The race air.** Draw each home's average speed from 0 to 14.4 cm/s, like `HOMES.md` says, because a fixed 5 cm/s is calmer than real homes. How fast the air turns is a guess, and `PLAN.md` has to say so. `judge.py` still flies the old straight wind.
5. **The old straight wind stays for now.** `judge.py`, `trip.py`, `practice.py`, `pilot_race.py` and `pretend_pico.py` still fly it.

To go on: `python -m pytest sim/runs/real_body/test_fast.py sim/runs/real_body/test_home_air.py` (about 6 minutes on a busy PC).
