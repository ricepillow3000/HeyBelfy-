# How far is Belfy's simulator from real flight?

23 December 2026. Belfy has never flown. **Measured** means someone measured it on a real thing, with a link. **Worked out** means math. **Guess** means a guess.

- Her height and the room's air matter most. The flat simulator has no height at all.
- Her flaps row, with a fast push and a slow return. The slow return holds her back. So I work out about 5 cm a second at full power, not 14. A different helper redid the sums and got 5.1, against 4.8 from my 3D simulator.
- She's about 0.90 m wide while flapping and 0.81 m with her flaps still. A bedroom door is about 0.71 m. Hanging on edge would fit, but it isn't faster and it makes height harder.
- A stiff flap 3 cm longer is the one I'd build first. I work out 6.6 cm a second.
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
| 4 FS0307 motors | [4.8 to 6 V, 0.10 to 0.09 s for 60 degrees, 0.5 to 0.6 kg cm](https://www.pololu.com/file/0J1429/FS0307-specs.pdf). Some shops say 6 to 8.4 V, which doesn't match | The booster gives [5.2 V](https://www.adafruit.com/product/4654). 1.2 flaps a second uses 44% of their speed and about a tenth of their strength (worked out) |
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
| Width with flaps still | **0.81 m** | **0.53 m** | Worked out. Her chip rests them straight out |
| A 30 inch door, [about 0.71 m open](https://www.marvin.com/blog/best-interior-door-size-for-home) | Doesn't fit, flapping or still. Only the bare balloon does, with 1 cm to spare | 10 cm to spare, flapping | Worked out. The door number comes from `HOMES.md` on `john/real-homes` |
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

**My pick: fly prototype 1 flat, in one room.** Height is already her biggest miss, and on edge makes it worse. But plan on no doors. Coasting through won't work either. When she stops flapping, her chip rests the flaps straight out, so she's still 0.81 m wide.

**A 5 minute doorway check, with the flaps on.** Do it once the 4 motors and flaps are taped on and the battery is unplugged. Point the flaps straight out. Measure her from flap tip to flap tip, and measure the open doorway. Then walk her through slowly, flat. I don't know if the film would bend past the frame or catch on it, so look for that. If doors turn out to matter more than height, on edge is the only way that fits.

## What would make her faster?

`flap_ideas.py` works these out. **Every speed here is worked out at full power, none is measured.** Her normal power is 60%, which is about half as fast. The motor column is how much of its top speed the motor needs. All of these can still back her up.

**Newer:** her chip now has the sharper push, 25%. Every "today" in this file was worked out with the old 35%. Don't add the wider swing or the faster flapping on top of it: the motor would need 85% or 93% of its top speed. In the table test below, half a turn now takes about 24 s.

| Change | Top speed | Push when still | Motor | What would change |
|---|---|---|---|---|
| Today's flap | 5.1 cm/s | 1.6 mN | 44% | |
| Normal power, 60% | 2.5 cm/s | 0.6 mN | 27% | |
| Taller flap, 15 cm | 5.8 cm/s | 2.4 mN | 44% | Film |
| **Longer flap, 20 cm** | **6.6 cm/s** | 2.5 mN | 44% | Film and rod. She gets 5 to 6 cm wider |
| Longer flap, 25 cm | 9.1 cm/s | 4.7 mN | 44% | It would swing into sensor 2's view |
| Wider swing, 55 degrees each way | 7.4 cm/s | 2.8 mN | 61% | `SERVO_SWING_US` 400 to 550. It would swing into sensor 2's view |
| Faster flapping, 1.8 a second | 8.8 cm/s | 3.6 mN | 66% | `FLAP_HZ` 1.2 to 1.8 |
| Sharper push, 25% of the stroke | 10.0 cm/s | 3.2 mN | 62% | `POWER_SHARE` 0.35 to 0.25 |
| 20 cm flap with the sharper push | 12.8 cm/s | 5.0 mN | 62% | Both |

- **No folding flaps on this Belfy.** The chip backs away from a wall by swapping the fast and slow half of each flap. I worked out that a flap that folds one way still pushes ahead then, so she'd push into the wall. Folding paddles do go faster [in water](https://mdpi.com/2313-7673/9/1/56). My sums for them are in commit 9e94265.
- **The firmware is John's call.** I changed nothing there. The best single number to try later is `POWER_SHARE`.
- **Who measured something close?** [Flappy](https://arxiv.org/html/2310.10853v2), a blimp with 53 cm wings, got 17.3 g of push from a wing. It pushed best at 1 to 1.5 flaps a second with a big swing. Above that the motor couldn't keep up. I found nobody who measured a sharper push on a stiff flap in air.

## The flap I'd build first

It's today's flap, 3 cm longer, with a second short rod so the film stays stiff. I work out 6.6 cm/s instead of 5.1. It stays 5 degrees or more clear of sensor 2's view, and it needs no new parts and no firmware change.

It costs her 2 things:

- **She gets wider:** 0.96 m flapping and 0.86 m with her flaps still. Today it's 0.90 and 0.81.
- **It breaks the 1 g limit** in [PARTS-DAY.md](../../../hardware/prototype-1/PARTS-DAY.md), step 7. I work out about 1.2 g a flap, so 4 weigh about 4.8 g and not 3 to 4. That leaves 1 to 2 g less for clay. Weigh them and put the real number in `part_flaps_g`.

1. Cut the film 20 cm long and 10 cm tall.
2. Cut 1 rod to 20 cm and 2 rods to 10 cm. Wrap each spot in tape first so it doesn't splinter.
3. Tape the long rod along the top edge. Tape a short rod down each end, so the film looks like a small flag with 3 stiff sides.
4. Tape the long rod to the motor's plastic arm, so the film starts 1.5 cm from the motor. Cover every rod end with tape.
5. Hold the arm and swing it fast. The film should stay flat like a card. If it folds, pull it tighter and tape it again.

Make 2 of these and put them through the table test. If they do what I worked out, make 2 more. Don't bother to test today's 17 cm flaps beside them: the gap is so small that you'd need about 9 clips of each to see it.

## The table test, 10 minutes

**This needs the motors, so it waits until John says so.** It shows how much push is left as the flaps speed up. She doesn't have to float for it. The best time is right after step 70 of [PARTS-DAY.md](../../../hardware/prototype-1/PARTS-DAY.md), when both front motors work, the bare joints are covered and the back motors aren't on yet.

> **Stay safe.** Switch OFF before you touch the stick, a flap or a wire. While it's on, keep fingers, faces and hair clear. Stay quiet too, because loud sounds make her wiggle.

You need a light stick about 80 cm long, sewing thread, tape, a ruler, the phone and 2 colored dots.

1. **Switch OFF.** Tape the front left motor on the left end and the front right one on the right end, 80 cm apart, shafts DOWN. Push the flaps on so they point straight out. Each motor's wires have to reach 40 cm along the stick, so don't cut them shorter in step 9 of [PARTS-DAY.md](../../../hardware/prototype-1/PARTS-DAY.md) if you want to do this test.
2. Tape the Pico, battery and booster in the middle, so no wire goes to the table. The sensors stay soldered on. Point them sideways, away from the stick, and keep 1 m clear all the way around, because they turn with the stick. Closer than 45 cm she backs away and spoils the clip.
3. Hang the stick level from 1.5 m or more of thread. Under its middle, put an orange dot and a green dot 30 cm apart along the stick, so both stay in the picture. Lay the phone on the floor, camera up, and close the doors.
4. Switch ON and step back. When the stick hangs still, start filming and hold `a` until it has made half a turn. That takes 41 to 44 seconds from a standstill with 17 cm flaps and 36 to 38 with 20 cm ones (worked out). Let go after 60 seconds even if it hasn't.
5. After each clip switch OFF, steady the stick by its middle, and let the air settle for 30 seconds. Do 3 clips with `a` and 3 with `d`.

Run this from the main folder, with your own clips. The 1.03 is for 20 cm flaps. For 17 cm ones write 1.0.

```
sim/.venv/Scripts/python.exe sim/runs/sim_to_real/fit_flight.py stick=C:/path/to/1.mp4 stick=C:/path/to/2.mp4 stick=C:/path/to/3.mp4 stick=C:/path/to/4.mp4 stick=C:/path/to/5.mp4 stick=C:/path/to/6.mp4 --dots 1.03
```

No script? Time the second quarter turn. The speed is 80.9 cm divided by the seconds, or 78.5 cm for 17 cm flaps.

At that steady speed the flaps have no push left. In between it's close to a straight line: at half that speed, about half the push is left (worked out).

| Steady speed at her normal 60% power | What it means |
|---|---|
| About 4.1 cm/s with 17 cm flaps | They act like stiff boards. My numbers hold |
| About 4.8 cm/s with 20 cm flaps | The long flap does what I worked out |
| Much slower, or it barely turns | The film may fold. `a` tells one flap to push back, and a folding one pushes ahead. Do the back test |
| Still speeding up when you let go | The flat simulator was right, and I'm wrong |

**The back test, 2 minutes. Say "back" and see if she goes back.**

1. Switch OFF. Pull the right flap off, and tape a coin or some clay there until the stick hangs level.
2. Switch ON, step back and hold `w` for 20 seconds. Write down which way the stick turns.
3. Switch OFF and steady it by its middle. Switch ON, step back and hold `s` for 20 seconds. **It has to turn the other way.**

If it turns the same way, the film folds and she can't back away from a wall. Don't fly with those flaps. Make the film stiffer and try again.

## John's test list

Tests 1 to 5 need no motors and take about 40 minutes. **Tests 6 and 7 need the motors, so they wait until John decides.** Do the table test and the back test first.

Set-up: put an orange dot in front and a green dot behind, on her underside, 30 cm apart. Lay the phone on the floor, camera up. Close the doors and turn off the fans. Keep both dots in the picture, and don't move the phone or change her clay between clips.

| Test | What to do | What it settles | Minutes | Repeat |
|---|---|---|---|---|
| 1. Lift | Tie her to a mug on the kitchen scale. Read it with and without her | Lift, and helium lost a day | 3 | Each day for 4 days, then before each flying day |
| 2. Balance | Move clay until she floats still and level for 1 minute | Weight to about 0.1 g, and tip | 10 | Every 2 hours of flying, and if the room warms 1 °C |
| 3. Room air | Let go of her and film 1 minute in the middle, by a door and by a heater | Real room air | 6 | Each room, once with the heat on |
| 4. Glide | Push her gently, 3 each way, and film 12 s | Drag | 10 | Again if the flaps or dots change |
| 5. Spin | Turn her gently, 3 each way, and film | Turning drag | 8 | Same as test 4 |
| 6. Fly, motors on | Flaps straight ahead, 3 each way, 12 s each. Start 2 from still and give 4 a gentle push. Then hold `s` for 10 s and see if she goes back | Push, top speed, and that she can back away | 13 | Each new flap shape |
| 7. Turn, motors on | Flaps turning on the spot, 3 each way | Turning speed and windup | 8 | Each new flap shape |

Then run `sim/.venv/Scripts/python.exe sim/runs/sim_to_real/fit_flight.py glide=C:/path/to/1.mp4 glide=C:/path/to/2.mp4 ...` from the main folder. The kinds are `glide`, `spin`, `fly` and `turn`. A `.csv` with `t,x,y,deg` works too. Where a name it prints is in `body.json`, the number goes there.

## Does the script find known answers?

All of this is **fake test data**, made from answers I picked. It shows the script works. It says nothing about the real Belfy.

| Fake test | Drag | Push | Top speed | Turning speed |
|---|---|---|---|---|
| Tracks, 6 of each, 12 s, from still | 3.1% off | 2.8% off | 6.2% off | 0.3% off |
| The same, 4 flights start with a gentle push | 3.1% off | 3.1% off | **1.7% off** | |
| Rougher air, 2 cm/s, glides only | 13% off | | | |
| Fake videos, 2 sets of 6 glides and 6 flights, with tilt, blur, swinging and missing frames | 4% and 1% off | 0% and 4% off | 5% and under 1% off | |
| Flights from my 3D simulator, which follows another rule | | 13% off | 0.2% off | |

The hanging stick, 6 clips with a small draft in each: the speed where push runs out is 2.3% off at full power and 3.8% off at 60%. I also ran the whole table test on 6 fake videos at 60%, with a leaning phone. It found 4.0 cm/s where I hid 4.1.

The error bars are honest: the hidden answer sat inside them 88 to 100% of the time, and 95% is the goal. With fewer than 3 runs of a kind the script refuses.

## Still a guess

- How hard her flaps push, how fast that fades, and whether the film folds by itself. The table test and test 6 settle it.
- Her drag with the flaps on. Georgia Tech's blimp had none.
- The air in John's own rooms, and how it changes from spot to spot. Both simulators blow the same air everywhere.
- Air close to walls and ceilings.
- Every width and speed for hanging on edge. Nobody has hung her that way.
- Her real lift, filled size and foil weight, until test 1.
- How warm the air is up high, and how fast her own balloon leaks.
