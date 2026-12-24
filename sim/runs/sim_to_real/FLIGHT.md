# How far is Belfy's simulator from real flight?

23 December 2026. Belfy has never flown. **Measured** means someone measured it on a real thing, with a link. **Worked out** means math. **Guess** means a guess.

- Her height and the room's air matter most. The flat simulator has no height at all.
- Her flaps row, with a fast push and a slow return. The slow return holds her back. So I work out about 5 cm a second at full power, not 14. Her push runs out at 7.5. Another helper redid that sum alone and got 6.6.
- Flapping, she's about 0.90 m wide and a bedroom door is about 0.71 m. Hanging on edge would fit, but it isn't faster and it makes height harder.
- A stiff flap 3 cm longer is the one I'd build first. I work out 6.4 cm a second.
- Georgia Tech flew a [blimp the same size](https://par.nsf.gov/servlets/purl/10212088), 0.7 m wide. Its real numbers check most of ours, but not the flaps.
- Her parts weigh about 8 to 12 g more than `body.json` said. She still floats, with less room for clay.

## What the flat simulator leaves out, biggest first

I flew the same 200 moves, 30 seconds each, and changed one thing at a time. The middle move goes 30 cm.

| What | Path change after 30 s | Where the size comes from |
|---|---|---|
| 1 g too heavy | 439 cm. She's on the floor in about 11 s | Measured drag on the [same size blimp](https://par.nsf.gov/servlets/purl/10212088), then worked out |
| Air at 12.4 cm/s | 120 cm | Measured middle value in [an empty house](https://www.osti.gov/biblio/6406023). Kitchens: 10.2 |
| 0.1 g too heavy | 49 cm lower. 22 cm if the air is 1 °C warmer each meter up | Worked out |
| Air at 5.3 cm/s | 28 cm | Measured middle value in [lived-in homes](https://www.osti.gov/biblio/6406023). The flat one can fly this |
| A drag that fits slow flight | 14 cm | [Georgia Tech's fit](https://par.nsf.gov/servlets/purl/10212088), from 20 real drops |
| Flaps that feel the air they row through | 11 cm, and 67 degrees of turning | Worked out from the flap program and the flat plate drag rule. Nobody has measured it on her |
| 1 g too much on her nose | 2 cm, but she tips 5 degrees, so her sensor looks 30 cm low at 3 m | Worked out |
| Swinging | under 1 cm. Her flaps tip her 0.1 degrees | Worked out. My simulator repeats [Georgia Tech's real swing](https://par.nsf.gov/servlets/purl/10212076), 1.39 s |

More on the air and the helium:

- Above a warm heater the air went [30 cm/s](https://www.e3s-conferences.org/articles/e3sconf/abs/2021/22/e3sconf_hvac2021_02002/e3sconf_hvac2021_02002.html) (measured). Behind a walking person it goes about [80% of their speed](https://pmc.ncbi.nlm.nih.gov/articles/PMC7520710/). Both beat her top speed.
- Doorways trade a lot of air once two rooms differ by [2 to 3 °C](https://pmc.ncbi.nlm.nih.gov/articles/PMC2129931/) (measured).
- 1 °C changes her lift by about 0.5 g (worked out).
- Helium loss: 0.5 to 1% a day, from [a forum post](https://www.physicsforums.com/threads/creating-a-long-life-helium-balloon.979148/), so a weak source. That's 0.6 to 1.2 g a day for her. One person's foil balloon [floated for 40 days](https://chadorzel.com/principles/?p=10263).
- I found no good numbers for air close to walls at her size.

## Do the two simulators agree?

I wrote `flight.py` from published equations and finished it before I read `real_body.py`'s math.

| Check | Flat | Mine | Real or published |
|---|---|---|---|
| Same 200 moves, same assumptions | | 1.4 cm and 3 degrees apart | |
| Air her edge drags along | 35% | 35% | [37% measured](https://par.nsf.gov/servlets/purl/10212088) |
| 1 g push for 7.3 s, on Georgia Tech's blimp | 1.33 m | 1.29 m, I use their drag | 1.29 m, from their fit |
| Swing time of Georgia Tech's blimp | can't swing | 1.38 s | [1.39 s measured](https://par.nsf.gov/servlets/purl/10212076) |
| Push standing still | 1.0 mN | 1.6 mN | 0.8 or 3.1 mN, scaled down from [Flappy's 17.3 g wing](https://arxiv.org/abs/2310.10853). Its paper doesn't say if 90 degrees is each way or in all |
| Top speed at full power | 13 cm/s | 5 cm/s | not measured |
| Speed at 0.6, her normal power | 7 cm/s | 2.4 cm/s | not measured |
| Turning at full power | 0.48 rad/s | 0.14 rad/s | not measured |

The math agrees. The assumptions don't. Mine is closer on height, swing and slow drag. On the flaps nobody knows yet, and my flaps are stiff boards while real mylar bends.

## What her real parts say

| Part | The maker's numbers | What it means |
|---|---|---|
| Balloon | [The shop](https://balloonwarehouse.com/product/36-silver-round-foil-balloon/) sells Qualatex's own, number 12683. [Qualatex's chart](https://www.balloons.com/docs/Qualatex-Helium-Chart.pdf) says 27 inches across when full, 4.4 cubic feet (125 L) and 66 g of lift | It's the balloon our numbers already use: 27.5 inches, 116 L, 70 g. Going by the chart, she'd move 5% less to 7% more air, and her top speed changes 2%. The shop lists no lift or foil weight |
| 4 FS0307 motors | [4.8 to 6 V, 0.10 to 0.09 s for 60 degrees, 0.5 to 0.6 kg cm](https://www.pololu.com/file/0J1429/FS0307-specs.pdf). Some shops say 6 to 8.4 V, which doesn't match | The booster gives [5.2 V](https://www.adafruit.com/product/4654). 1.2 flaps a second uses 44% of their speed and under 10% of their strength (worked out) |
| 400 mAh battery | [8.2 g](https://www.adafruit.com/product/3898). No top current listed | About 45 minutes of nonstop flapping, somewhere from 35 to 95 (worked out from [50 to 60 mA a motor](https://www.pololu.com/file/0J1429/FS0307-specs.pdf) and [60 to 80 mA for a Pico 2 W](https://peppe8o.com/?p=8819)) |
| Battery cable | [500 mm, 26 AWG](https://www.adafruit.com/product/1131) | Only a short cut piece flies, about 0.5 g (guess) |

- **Weight.** `body.json` now says 52.8 to 62.5 g, not 44.6 to 50.7. The motor cards, the diode and most of the wire were missing. With 66 to 70 g of lift that leaves 3.5 to 17 g for clay. Helium at 95% [lifts 60 to 67 g](../../../hardware/prototype-1/shopping-list.md), so then she may not float.
- **No flight changed.** I flew 120 practice trips with the old and the new weights, in both `real_body.py` and `fast.py`. Every number came out the same. A test now fails if `body.json` and `PARTS-DAY.md` drift apart.
- **Stuck flaps.** 4 stuck motors ask for 1.7 A, and the booster gives about 1 A. She could restart.

## Which way should she hang?

The plan is flat, like a frisbee, with her seam as the level edge. [MJ's drawing](../../../hardware/prototype-1/progress/2026-12-22-sensor-and-balloons/diagrams/belfy-body-layout.png) shows it, and the parts ring goes [5 cm below the seam](../../../hardware/prototype-1/wiring.md). `on_edge.py` flew both ways in my 3D simulator.

| | Flat, the plan | On edge, like a coin | Where it comes from |
|---|---|---|---|
| Balloon's width | 0.70 m | 0.42 m | Worked out from 27.5 inches across |
| Width while flapping | **0.90 m** | **0.61 m** | Worked out. Flaps reach 18.5 cm from the motor |
| A 30 inch door, [about 0.71 m open](https://www.marvin.com/blog/best-interior-door-size-for-home) | 1 cm to spare with flaps tucked. No room to flap | 10 cm to spare, flapping | Worked out. The door number comes from `HOMES.md` on `john/real-homes` |
| Drag going forward | 0.0125 N per m/s | The same | [Measured](https://par.nsf.gov/servlets/purl/10212088) on a blimp her size |
| Drag going sideways | 0.0125 | 0.048 | Same source, turned on its side |
| Drag going up or down | 0.048 | 0.0125 | Same source, turned on its side |
| Top speed ahead | 4.8 cm/s | 4.8 cm/s | Worked out |
| Turning | 0.14 rad/s | 0.14 rad/s | Worked out |
| 0.1 g too heavy, after 30 s | 50 cm lower | 133 cm lower | Worked out |
| A 5 cm/s side draft, after 10 s | Moves her 14 cm | Moves her 27 cm | Worked out |

**Standing on edge gets her through doors, but it doesn't make her faster.** Her balloon is a circle in the plane of the seam. Going forward she already cuts the air with that thin edge, so both ways have the same drag. Her flaps can't push her sideways either way.

What on edge would break:

- **Height.** This is the big one. She falls or climbs about 2.7 times as far for the same small weight mistake, and she has no way to hold her height.
- **Balance.** About 46 g, clay included, would move to the bottom edge. She'd stand up well there, and a swing would take about half as long.
- **Flaps.** The motors move onto her 2 flat faces. The front flap then comes within 6 degrees of the middle of sensor 2's view, so sensor 2 or that motor has to move.
- **Sensors.** The nose sensor's spot is right on the seam, which is wrinkled. I'd guess it has to go beside the seam on a small wedge. She'd be 0.70 m tall, so tables and lamps are easier to hit, and her nose looks out at the middle of that.
- **Seam.** The seam becomes her front, top and bottom edge, so it touches door frames first. A bad seal is a [known way foil balloons leak](https://support.bargainballoons.ca/support/solutions/articles/27000056581-common-issues-damages-and-solutions-with-foil-ballons). I found no test of seams rubbing on door frames.
- **Turning.** Tall thin shapes [try to swing broadside](https://mitocw.ups.edu.ec/courses/mechanical-engineering/2-154-maneuvering-and-control-of-surface-and-underwater-vehicles-13-49-fall-2004/lecture-notes/lec8.pdf). At 5 cm/s that's small: with one side 5% weaker she veers 19 degrees in a minute, and 17 lying flat.

**My pick: fly prototype 1 flat, in one room.** Height is already her biggest miss, and on edge makes it worse. But plan on no doors. Tucking her flaps and coasting won't do it: she coasts about 0.7 m and needs about 0.8 m to get all 4 flaps past the frame.

**A 5 minute check before any tape goes on.** Fill the balloon, measure it and the doorway with a tape measure, then walk it through both ways. If doors turn out to matter more than height, on edge is the only way that fits.

## What would make her faster?

`flap_ideas.py` works these out. **Every speed here is worked out at full power, none is measured.** Her normal power is 60%, which is about half as fast. The motor column is how much of its top speed the motor needs.

| Change | Top speed | Push when still | Can she back up? | Motor | What would change |
|---|---|---|---|---|---|
| Today's flap | 4.9 cm/s | 1.5 mN | Yes | 44% | |
| Normal power, 60% | 2.5 cm/s | | Yes | 26% | |
| Taller flap, 15 cm | 5.7 cm/s | 2.3 mN | Yes | 44% | Film |
| **Longer flap, 20 cm** | **6.4 cm/s** | 2.4 mN | Yes | 44% | Film and rod |
| Longer flap, 25 cm | 8.9 cm/s | 4.5 mN | Yes | 44% | It would swing into sensor 2's view |
| Wider swing, 55 degrees each way | 7.2 cm/s | 2.6 mN | Yes | 61% | `SERVO_SWING_US` 400 to 550. It would swing into sensor 2's view |
| Faster flapping, 1.8 a second | 8.2 cm/s | 3.2 mN | Yes | 66% | `FLAP_HZ` 1.2 to 1.8 |
| Sharper push, 25% of the stroke | 9.6 cm/s | 3.0 mN | Yes | 62% | `POWER_SHARE` 0.35 to 0.25 |
| 20 cm flap with the sharper push | 12.3 cm/s | 4.7 mN | Yes | 62% | Both |
| 1 big folding pane | 3.3 cm/s | 0.8 mN | Barely | 44% | Too slow to swing shut |
| 3 narrow folding panes | 10.3 cm/s | 2.5 mN | **No** | 44% | Film, rods and hinges |

- **Folding flaps can't back up.** The chip backs away from a wall by swapping the fast and slow half of each flap. A folding flap still pushes forward then, with about 0.8 mN. She'd push into the wall she's trying to leave. So I wouldn't put them on this Belfy.
- **The firmware is John's call.** I changed nothing there. The best single number to try later is `POWER_SHARE`.
- **Who measured something close?**
  - [Flappy](https://arxiv.org/html/2310.10853v2), a blimp with 53 cm wings: 17.3 g of push from a wing. It pushed best at 1 to 1.5 flaps a second with a big swing. Above that the motor couldn't keep up.
  - [A swimming robot with folding paddles](https://mdpi.com/2313-7673/9/1/56): almost 5 times more push forward than back, and 32 cm/s in water.
  - [A duck foot paddle](https://arxiv.org/html/2409.14707v1): snapping open quickly made it 2.4 times as efficient as a loose folding paddle. Slow opening is what costs a folding flap.
  - I found nobody who measured a sharper push on a stiff flap in air.

## The flap I'd build first

It's today's flap, 3 cm longer, with a second short rod so the film stays stiff. I work out 6.4 cm/s instead of 4.9, she can still back up, and the flap stays 5 degrees or more clear of sensor 2's view. It needs no new parts and no firmware change. It weighs about 1.2 g, so 4 of them add 1 to 2 g to her (worked out).

1. Cut the film 20 cm long and 10 cm tall.
2. Cut 1 rod to 20 cm and 2 rods to 10 cm. Wrap each spot in tape first so it doesn't splinter.
3. Tape the long rod along the top edge. Tape a short rod down each end, so the film looks like a small flag with 3 stiff sides.
4. Tape the long rod to the motor's plastic arm, 1.5 cm from the motor. Cover every rod end with tape.
5. Hold the arm and swing it fast. The film should stay flat like a card. If it folds, pull it tighter and tape it again.

Make 2 first and put them on the table test below. Make the other 2 if they win. Weigh them, and do the lift test again.

## The 10 minute table test

**This needs the motors, so it waits until John says so.** It shows how much push is left as the flaps speed up. She doesn't have to float for it, so it goes before test 6.

You need a light stick about 80 cm long, sewing thread, tape, a ruler, the phone and 2 colored dots.

1. Tape the front left motor and flap on the left end and the front right one on the right end, both pointing out. The middles of the 2 flaps should be 1 m apart.
2. Tape the Pico, battery and booster in the middle, so no wire goes to the table. Unplug the distance sensors, or keep everything 50 cm away from them.
3. Hang the stick level from 1.5 m or more of thread. Put an orange dot under one end and a green dot under the other. Lay the phone on the floor, camera up. Close the doors and wait until the stick is still.
4. Hold `a` for 40 seconds and film it. Let the air settle for 30 seconds. Do it 3 times with `a` and 3 times with `d`.
5. Run `python fit_flight.py stick=1.mp4 stick=2.mp4 ... --dots 1.0`.

No script? Time the second quarter turn. The speed is 78.5 cm divided by the seconds.

At that steady speed the flaps have no push left. In between it's close to a straight line: at half that speed, about half the push is left (worked out).

| Steady speed at her normal 60% power | What it means |
|---|---|
| About 4 cm/s, half a turn in 39 s | The flaps act like stiff boards. My numbers hold |
| About 4.7 cm/s, half a turn in 33 s | What the 20 cm flap should do |
| 10 cm/s or more | The film folds by itself on the way back. Then check that she can still back up |
| Still speeding up after 40 s | The flat simulator was right, and I'm wrong |

## The change I'd make in real_body.py and fast.py

I didn't touch those files. These lines are for their owner, on top of `john/race-ground`. They only work with `like_chip`, so old flights stay the same.

```python
# real_body.py, under GENTLE
FLAPS_STALL_M_S, FLAPS_STALL_RAD_S = 0.075, 0.14

# real_body.py, _fly: these two lines replace the self.spin += line
rowing = np.abs(self.firmware.power).mean() if self.like_chip else 0.0
self.spin += (wind * (turn - rowing * self.spin / FLAPS_STALL_RAD_S) - wind / p.spin_top ** 2 * self.spin * abs(self.spin)) * DT
# real_body.py, _fly: just before self.vel = ...
push -= rowing * (through_air @ ahead) / FLAPS_STALL_M_S

# fast.py, step: these two lines replace the spin += line (import both names from real_body)
rowing = (abs(left_flap) + abs(right_flap)) / 2 if like_chip else 0.0
spin += (wind * (turn - rowing * spin / FLAPS_STALL_RAD_S) - wind / spin_top ** 2 * spin * abs(spin)) * DT
# fast.py, step: just after speed = math.sqrt(...)
push -= rowing * (ax * math.cos(heading) + ay * math.sin(heading)) / FLAPS_STALL_M_S
```

What it does to 200 practice trips (homes 10000 to 10099, empty and furnished, front sensor only, `john/race-ground` at 5284f84):

| Player, room air | Floor seen, empty | Floor seen, furnished | Hard hits in 200 trips |
|---|---|---|---|
| Simple pilot, 5 cm/s | 9.51 to 6.74 m² | 5.23 to 4.46 m² | 2 to 1 |
| Simple pilot, 10 cm/s | 7.61 to 7.30 m² | 5.10 to 5.13 m² | 23 to 81 |
| Saved brain, 5 cm/s | 6.14 to 6.14 m² | 4.14 to 4.14 m² | 0 to 0 |
| Saved brain, 10 cm/s | 6.58 to 6.78 m² | 4.76 to 4.85 m² | 6 to 36 |
| Floating still, 5 and 10 cm/s | no change | no change | 11 to 11 |

Flapping holds on to the air, so moving air carries her along faster. I think that's why the hits go up.

Two tests in `test_judge.py` would need longer trips. They wait 90 seconds for her to reach a wall, and with this change she takes 142.

## Which methods are worth using?

| Method | In plain words | Did it work on a real robot? | For Belfy |
|---|---|---|---|
| System identification | Measure the real thing, then fix the simulator | Yes. Georgia Tech's fit matched [98 to 99%](https://par.nsf.gov/servlets/purl/10212088) of a drop it hadn't seen. A real drone with a [wrong weight](https://arxiv.org/abs/2412.11764) couldn't fly its path. With the right one it was 2.8 cm off | **First.** That's the test list below |
| Domain randomization | Practise in many different bodies | It depends. With the push 30% wrong, the same drone's miss fell from [10.7 to 3.5 cm](https://arxiv.org/abs/2412.11764). With its weight already known, it got worse, 2.8 to 4.1 cm or more | **Now**, for push, air and weight. Shrink the ranges after each test |
| Residual model | Learn what the physics still gets wrong | Yes, on a blimp: [62% less error](https://arxiv.org/abs/2404.18580) on flights like its practice, only 7% less on new ones. It took 140 flights and tracking cameras | **Later.** Too few flights |
| Residual learning on a simple pilot | A brain adds small fixes to a pilot | [47% better than a good pilot](https://arxiv.org/abs/2203.05360), in a simulator. It flew for real, but the authors say that flight isn't a fair comparison | **Maybe**, after test 4 |
| Motor and delay models | Copy how late the motors are | Little gain. Georgia Tech measured [28 ms](https://par.nsf.gov/servlets/purl/10212076) and ignored it | **Done already.** Being 0.1 s late is under 1 cm for her |
| Swing control | Use the motors to stop a swing | Yes, about [70 to 160 times less](https://par.nsf.gov/servlets/purl/10212076) swing | **No.** She barely swings, and her flaps can't tip her |

## John's test list

Tests 1 to 5 need no motors and take about 40 minutes. **Tests 6 and 7 need the motors, so they wait until John decides.**

Set-up: put an orange dot in front and a green dot behind, on her underside, 30 cm apart. Lay the phone on the floor, camera up. Close the doors and turn off the fans. Keep both dots in the picture, and don't move the phone or change her clay between clips.

| Test | What to do | What it settles | Minutes | Repeat |
|---|---|---|---|---|
| 1. Lift | Tie her to a mug on the kitchen scale. Read it with and without her | Lift, and helium lost a day | 3 | Each day for 4 days, then before each flying day |
| 2. Balance | Move clay until she floats still and level for 1 minute | Weight to about 0.1 g, and tip | 10 | Every 2 hours of flying, and if the room warms 1 °C |
| 3. Room air | Let go of her and film 1 minute in the middle, by a door and by a heater | Real room air | 6 | Each room, once with the heat on |
| 4. Glide | Push her gently, 3 each way, and film 12 s | Drag | 10 | Again if the flaps or dots change |
| 5. Spin | Turn her gently, 3 each way, and film | Turning drag | 8 | Same as test 4 |
| 6. Fly, motors on | Flaps straight ahead, 3 each way, 12 s each. Start 2 from still and give 4 a gentle push | Push and top speed | 12 | Each new flap shape |
| 7. Turn, motors on | Flaps turning on the spot, 3 each way | Turning speed and windup | 8 | Each new flap shape |

Then run `python fit_flight.py glide=1.mp4 glide=2.mp4 spin=3.mp4 ...`. A `.csv` with `t,x,y,deg` works too. Where a name it prints is in `body.json`, the number goes there.

## Does the script find known answers?

All of this is **fake test data**, made from answers I picked. It shows the script works. It says nothing about the real Belfy.

| Fake test | Drag | Push | Top speed | Turning speed |
|---|---|---|---|---|
| Tracks, 6 of each, 12 s, from still | 3.1% off | 2.8% off | 6.2% off | 0.3% off |
| The same, 4 flights start with a gentle push | 3.1% off | 3.1% off | **1.7% off** | |
| Rougher air, 2 cm/s, glides only | 13% off | | | |
| Fake videos, 2 sets of 6 glides and 6 flights, with tilt, blur, swinging and missing frames | 4% and 1% off | 0% and 4% off | 5% and under 1% off | |
| Flights from my 3D simulator, which follows another rule | | 13% off | 0.2% off | |

The hanging stick, 6 clips with a small draft in each: the speed where push runs out is 2.3% off at full power and 3.8% off at 60%.

The error bars are honest: the hidden answer sat inside them 88 to 100% of the time, and 95% is the goal. With fewer than 3 runs of a kind the script refuses.

## Still a guess

- How hard her flaps push, how fast that fades, and whether the film folds by itself. The table test and test 6 settle it.
- Her drag with the flaps on. Georgia Tech's blimp had none.
- The air in John's own rooms, and how it changes from spot to spot. Both simulators blow the same air everywhere.
- Air close to walls and ceilings.
- Every width and speed for hanging on edge. Nobody has hung her that way.
- Her real lift, filled size and foil weight, until test 1.
- How warm the air is up high, and how fast her own balloon leaks.
