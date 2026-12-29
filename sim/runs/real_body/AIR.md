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

1. **Check the step with a Belfy who flaps.** For one who only drifts, today's step passes rule 3, see the end. Nobody has checked one who flaps, and that's what the race does. Until then, no room score in this air counts.
2. **Are the hard hits real?** At 10 cm/s a Belfy who never moves got 571 in 200 trips with only the drag. Write down her speed into the wall and the air's at each touch. My guess, not checked: with only the drag she can't slow down in time, and air slowing down at a wall should push her back. Our hard line is 6 cm/s into the wall (`GENTLE` in `real_body.py`), not 12. The 12 is in the older `belfy_env.py`.
3. **One switch for sliding along walls**: free, as now, or none. Fly both for always forward, random and never moves, and see if the order changes. Nobody has measured foil on a wall.
4. **The race air.** Draw each home's average speed from 0 to 14.4 cm/s, like `HOMES.md` says, because a fixed 5 cm/s is calmer than real homes. How fast the air turns is a guess, and `PLAN.md` has to say so. `judge.py` still flies the old straight wind.
5. **The old straight wind stays for now.** `judge.py`, `trip.py`, `practice.py`, `pilot_race.py` and `pretend_pico.py` still fly it.

To go on: `python -m pytest sim/runs/real_body/test_fast.py sim/runs/real_body/test_home_air.py` (about 6 minutes on a busy PC).

## Why two step sizes ended apart (24 December 2026, afternoon)

Everything here is simulated, in level 9 homes, with a Belfy who never moves for 3 minutes.

The air was looked up at the start of each 0.3 s look and then held. So the air she felt was 0.1 s old on average, and old air pushes her out of every swirl. That's the step's fault, not a wall or door bug: homes where she never touched anything had it too. Turning air then makes a small miss grow, and that part is real. Two trips that start 1 cm apart can end meters apart.

The fix: look the air up for where she'll be 0.1 s later, the middle of the look (`SOON` in `real_body.py`). It's still one look. Working out where she'll be costs a little: 18.9 microseconds a move, not 17.2 (timed in turns, 6 times).

How far from the finest step (0.0047 s) she ends, typical of 60 homes at 5 cm/s:

| Way | Off by |
|---|---|
| 0.3 s, air from the start of the look (before) | 75 mm |
| 0.3 s, air for the middle of the look (now) | 18 mm |
| air looked up every 0.1 s | 19 mm |
| finest step, but she starts 1 cm away | 38 mm |

- A different way to add up the steps (RK4) lands where the smallest steps do. In 4 homes where she touches nothing, the old way was 0.03 to 2.4 m off, the new way 0.3 to 10 cm.
- Air that spins like a plate should carry her round in a circle. The old way ended 19 mm off after 63 s, the new one 0.15 mm. That's the test in `test_fast.py`.
- Swirls that move are known to mix things this way: [Aref, 1984](https://doi.org/10.1017/S0022112084001233). I read only the short summary.

**The 400 home check.** I wrote its bar before flying homes 49000 to 49399, at 5 and 10 cm/s. A step passes when both of these hold at both speeds:

1. Its middle trip ends closer to the finest one than the trip that starts 1 cm away does.
2. For new rooms, floor seen, way flown, distance from her start, share of time touching and hard hits, the average difference is 0 within 2.87 standard errors. For floor, way flown and distance, that range is also narrower than 10% of the average.

The cheapest step that passes wins. To run it: `python sim/runs/real_body/air_step_check.py 49000 49399`.

**What came out: ours missed, by 1 number of the 12.** In 5 cm/s air she touches things 0.4 points too much of the time (0.40 +-0.34, and 0 has to be inside). The other 11 are fine.

| Way | Middle trip off by, 5 and 10 cm/s | Numbers that are off | Passes? |
|---|---|---|---|
| 0.3 s, air from the start of the look (before) | 9.4 and 39.5 cm | 4 of 12: way flown at both speeds, floor and hard hits at 10 cm/s | no |
| 0.3 s, air for the middle of the look (now) | 1.1 and 4.4 cm | 1 of 12: touching at 5 cm/s | no |
| air looked up every 0.1 s | 1.2 and 4.2 cm | none | **yes, the cheapest** |
| everything every 0.05 s | 0.6 and 1.9 cm | 1 of 12: touching at 5 cm/s | no |
| everything every 0.025 s | 0.3 and 0.9 cm | none | yes |
| finest step, but she starts 1 cm away | 3.9 and 6.0 cm | none | the bar for the middle trip |

Before the fix, at 10 cm/s she flew 6% too far, saw 6% too much floor and got 14% too many hard hits.

**A wrong copy flew this table, and the 60 home table above.** Rule 2 below says what was wrong with it. The miss stays a miss, and I won't fly these 400 again.

**Rule 2, for the next try.** Written before flying homes 35500 to 38499, which nobody has used. The old 400 homes stay judged by the old rule: a miss. I had seen the old table when I wrote this, so every limit below comes from the race's own plan (`brain_race/PLAN.md`), not from the table.

The old ranges were already widened for 12 numbers at once: +-2.87 standard errors is 95% for all 12 together. So that miss is probably real, just small. What the old rule didn't say is how small is too small to matter. This one does: an error may be at most half of the smallest gap the race can see. Then an error this size is too small to look like a real gap in the race, at least for a Belfy who drifts.

| Number | Smallest gap the race can see | Biggest error allowed |
|---|---|---|
| New rooms | 26%: 0.06 of random's 0.228 rooms a trip | 12.5% |
| Floor seen | 6.4%: 0.3 of the 4.7 m2 pass line | 3.2% |
| Hard hits | 13%: 40 more than random's 308 in 1,200 trips | 6.5% |
| Way flown, distance from her start, share of time touching | the race doesn't score them, so they get the rooms' limit | 12.5% |

- **Who flies:** a Belfy who never moves, 3 minutes, at 5 and at 10 cm/s, in 3,000 homes. Two ways: today's fix, and air looked up every 0.1 s. Both against the same trip with everything every 0.3/32 s.
- **A way passes** when, for all 12 numbers, the whole range (the average gap +-2.87 standard errors) fits inside the limit. A range that's too wide to fit is a fail too. The cheapest way that passes wins. If neither passes, nobody wins.
- **Why 3,000:** a perfect way then passes about 9 times in 10 on the hardest number, new rooms (worked out from the spread in the old 400).
- **Not covered:** a Belfy who flaps.

To run it, in 3 parts: `python sim/runs/real_body/air_rule2.py fly 35500 36499 part1.npy`, and so on, then `python sim/runs/real_body/air_rule2.py judge part1.npy part2.npy part3.npy`.

**The first try doesn't count.** It said both ways pass, but a wrong copy flew it. To go fast, these homes are flown by `drift()` in `air_step_check.py`, a quick copy of a Belfy who never moves. When she touches two things at once, `fast.py` first lists everything she touches, then pushes her off each one. My copy looked again after every push. In 200 trips next to `fast.py` itself, 8 ended somewhere else: 4 by more than 5 cm, the worst by 2.93 m. My old check looked at only 3 homes and missed it.

I fixed the copy and planned to fly the same 3,000 homes again. That plan was dropped before any of it flew. Rule 3 says why.

What the first try said, average gap and range:

| Number | Limit | Today's fix, 5 cm/s | Today's fix, 10 cm/s | Every 0.1 s, 5 cm/s | Every 0.1 s, 10 cm/s |
|---|---|---|---|---|---|
| New rooms | 12.5% | +1.4% +-4.0% | -0.2% +-5.4% | +1.7% +-3.9% | +3.1% +-4.8% |
| Floor seen | 3.2% | +0.0% +-0.3% | +0.3% +-0.7% | -0.0% +-0.3% | +0.6% +-0.7% |
| Way flown | 12.5% | +0.2% +-0.2% | +0.3% +-0.5% | +0.2% +-0.2% | +0.6% +-0.5% |
| Distance from her start | 12.5% | +0.1% +-0.7% | +0.0% +-1.3% | +0.2% +-0.7% | +0.2% +-1.3% |
| Share of time touching | 12.5% | +1.0% +-1.0% | +0.9% +-1.7% | +1.4% +-0.9% | +0.5% +-1.6% |
| Hard hits | 6.5% | -1.3% +-2.2% | +0.3% +-1.9% | -1.6% +-2.3% | +0.5% +-1.8% |

**Rule 3, the one that counts.** Written before flying homes 26000 to 28999. I searched every copy of this project on this PC and found nobody who used them.

The Belfy in the first try wasn't the race's Belfy. The race flies `like_chip`, where her still flaps catch the air like small vanes. That moves her a lot: in 200 trips she ended 14 cm away in the middle one, and up to 3.6 m. A pass for a body the race doesn't use helps nobody.

- **What's new:** `drift()` now flies `like_chip`, and pushes her off things in the same order as `fast.py`. The homes are new too, because I had already seen numbers from the old ones.
- **What's the same:** the limits, the two ways, the truth with everything every 0.3/32 s, both speeds, and the judge.
- **Before it flies,** the copy has to end exactly where `fast.py` does, to the last digit, in 800 trips: 200 in homes 35500 to 35599 and 600 in homes 38500 to 38799. `test_home_air.py` keeps 5 trips where she touches two things at once.
- **That bar was 0.01 mm at first, and it was missed:** 799 of 800 trips made it. Home 38617 at 10 cm/s ended 0.03 mm away.
- **The miss was only rounding.** The two first part at look 12, by 0.000000000000015 m (1.5e-14), before she touches anything. Swirling air makes that grow. I also nudged her start in `fast.py` by about 1e-15 m, 20 ways: 16 of the 20 ended at least 0.03 mm from the trip without a nudge, and the worst ended 8.3 mm away.
- **I fixed it anyway.** The copy now adds its numbers in the same order as `fast.py`, so the bar is stricter than before.
- **It counts, whatever it says.** All 3 parts get judged together, once.
- **The air itself:** `like_chip` changes how she's pushed, not how the air is looked up.
- **Still not covered:** a Belfy who flaps.

To run it: `python sim/runs/real_body/air_rule2.py fly 26000 26999 part1.npy`, then 27000 to 27999 and 28000 to 28999, then `judge` with all 3 parts.

**What came out: both ways pass, on all 12 numbers.** The cheapest one wins, and that's today's fix, which is already in both simulators. So looking the air up every 0.1 s isn't needed. All 800 trips of the check before it matched `fast.py` to the last digit. Average gap and range, 3,000 homes, simulated:

| Number | Limit | Today's fix, 5 cm/s | Today's fix, 10 cm/s | Every 0.1 s, 5 cm/s | Every 0.1 s, 10 cm/s |
|---|---|---|---|---|---|
| New rooms | 12.5% | -0.5% +-3.1% | -1.4% +-5.0% | -0.3% +-3.0% | +0.4% +-5.6% |
| Floor seen | 3.2% | -0.2% +-0.3% | +0.1% +-0.7% | -0.2% +-0.3% | +0.1% +-0.7% |
| Way flown | 12.5% | +0.1% +-0.2% | +0.1% +-0.5% | +0.1% +-0.2% | +0.3% +-0.5% |
| Distance from her start | 12.5% | -0.0% +-0.8% | +0.5% +-1.5% | +0.1% +-0.8% | +0.2% +-1.5% |
| Share of time touching | 12.5% | +1.8% +-1.0% | +1.5% +-1.6% | +1.9% +-1.0% | +1.3% +-1.6% |
| Hard hits | 6.5% | +0.0% +-2.5% | +0.6% +-1.9% | +0.1% +-2.4% | -0.1% +-1.8% |

- **One error is real, just small:** at 5 cm/s her share of time touching things comes out about 2% too high, both ways. The old 400 homes missed on that same number.
- **What the fault in the first try did:** no number changed sides, but the new Belfy and the new homes changed too, so this doesn't show the fault's own size.
- **The air changed a bit since.** `home_air.py` rolls one die less for each wave now, so the same home gets other air. I didn't fly these 3,000 homes again. I checked 45 homes in the newer air, and the quick copy still ends exactly where `fast.py` does.
- **Not proven:** a Belfy who flaps, and whether this air is like the air in a real home. Someone else still has to check this result.
