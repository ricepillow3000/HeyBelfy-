# What her distance sensor really says

`sensor.py` is a small pretend VL53L1X, set up the way her Pico sets the real one: Medium mode, 33 ms a look, Pololu's library 1.3.1. Her nose isn't wired into it yet. Nobody has measured her own sensor for this, so every number below comes from other people's tests, from sums, or from a guess:

- **Measured** means somebody else measured it on this kind of chip, ST's own sheet included. Nobody measured hers.
- **Worked out** means sums or pretend flights with `sensor.py`. It's only as true as the guesses inside.
- **Guess** means nobody knows yet.

She has one working sensor today, on her nose. The second one is bought but isn't wired, so she hears nothing from it. The plan is to point it 28 degrees to her left, read off a drawing (guess). Every flight in this note used her nose sensor only.

## An arm at the edge of her view

The chip doesn't report the nearest thing. ST, who makes it, says it [averages all the light that comes back](https://cdn.sparkfun.com/assets/learn_tutorials/7/8/4/an5231-cover-window-guidelines-for-the-vl53l1x-longdistance-ranging-timeofflight-sensor-stmicroelectronics.pdf) (AN5231 Rev 1, section 5.3), and near or shiny things count for more. A lab hung a dark square 1 m in front of a wall and [got the same thing](https://lucask07.github.io/pdf/JSEN2971595.pdf) (Fig. 10c): with the square at 1.5 m, the chip said 2.44 m, almost the wall.

So for an arm 33 cm from her nose, with a wall behind it, she hears this (worked out, with a typical chip in office light, an arm that sends back 50% of the light and a wall that sends back 70%):

| How much of her view the arm fills | Wall at 1 m | Wall at 2 m | Wall at 3.35 m |
|---|---|---|---|
| 1% | 0.96 m | 1.65 m | nothing there |
| 5% | 0.83 m | 1.03 m | 0.95 m |
| 10% | 0.72 m | 0.76 m | 0.66 m |
| 30% | 0.51 m | 0.47 m | 0.42 m |

She slows down under 0.9 m and backs off under 0.45 m. The arm has to fill about 3 to 7% of her view before she slows, and 25 to 41% before she backs off (worked out). The two distances are settings in her program.

Her view is a square, [27 degrees corner to corner](https://www.st.com/resource/en/application_note/an5191-using-the-programmable-region-of-interest-roi-with-the-vl53l1x-timeofflight-sensor-stmicroelectronics.pdf) (AN5191 section 2) and so about 19 side to side. SparkFun's [board file](https://github.com/sparkfun/Qwiic_Distance_VL53L1X) has the chip straight on the board, so a level board gives a level square.

I tried it on one saved home day in full 3D (worked out, home 10018, 63 moments, 200 different chips, colors and lights each):

| | Sensor level | Turned 45 degrees |
|---|---|---|
| Something inside 0.9 m of her nose, in view | 17% | 25% |
| She hears it as under 0.9 m | 13% | 13% |
| Something inside 0.45 m, in view | 11% | 14% |
| She hears it as under 0.45 m | 7% | 7% |

Turning it puts more in view, but only as thin slivers in the corners, and the chip mostly loses those in the wall behind. At one moment a person's sleeve is 0.33 m away in a corner of the turned view. It fills 0.5% of it, and none of 2,000 chips heard it.

Her view also reaches things above and below her, which the flat practice homes don't have. On that day, the flat view and the full one gave answers over 10 cm apart in 1% of looks. That's one day in one home, so it's a hint, not proof.

## Every number

| Name | Value | Kind | From |
|---|---|---|---|
| photons | 86.9 | measured by others | [Jans 2020](https://lucask07.github.io/pdf/JSEN2971595.pdf) Fig. 3a |
| floor | 0.86 | worked out | Jans 2020 Fig. 3b |
| still_mm | 1.42 | worked out | fit to Jans 2020 Figs. 2 and 5 |
| shot | 37.6 | worked out | the same fit |
| stray | 21.2 | worked out | the same fit |
| spads | 211 | measured by others | [ST forum](https://community.st.com/imaging-sensors-49/vl53l1x-spurious-readings-when-nothing-is-in-range-163669), one person's chip |
| target | 20,000 | worked out | [Pololu's library](https://github.com/pololu/vl53l1x-arduino), TargetRate |
| gate_m | 2.92 m | worked out | Pololu's library and [ST's datasheet](https://www.pololu.com/file/0J1506/vl53l1x.pdf) DS12385 Rev 8 Table 5 (Table 4 in this older copy) |
| corner | 13.5 degrees | measured by others | ST's datasheet Table 20 and [AN5191](https://www.st.com/resource/en/application_note/an5191-using-the-programmable-region-of-interest-roi-with-the-vl53l1x-timeofflight-sensor-stmicroelectronics.pdf) section 2 |
| white | 0.88 | measured by others | ST's datasheet section 7.1 |
| near_m | 0.04 m | measured by others | ST's datasheet section 7.3 |
| least | 1,500 | worked out | Pololu's library, MIN_COUNT_RATE_RTN_LIMIT |
| strength | 0.5 to 1.1 | guess | the gap between ST's typical and worst chips, Table 17 |
| offset | -0.02 to 0.02 m | measured by others | ST's datasheet Table 17. How it's spread is a guess |
| gain | -0.02 to 0 | measured by others | Jans 2020 Fig. 2 and [PiWars 2019](https://piwars.abstracthorizon.org/posts/2019/02/10/vl53l1x_tof_sensor/) |
| light | 1 to 50 | guess | ST's light levels, section 7.1. Which room has which is a guess |
| glare | 0.1 to 0.62 | guess | 0.62 fits ST's Table 18, and Pololu's looser limits may see farther |
| smudge | 0 to 0.2 | guess | AN5231 Rev 1 section 7 |
| edge | 0 to 1 | guess | how much weaker a corner is than the middle. AN5191 section 2 |
| jitter | 1 to 3 | measured by others | Jans 2020, and [Komarizadehasl 2022](https://www.mdpi.com/2076-3417/12/6/3186) Tables 6 and 7 |
| paint | 0.5 to 0.9 | guess | how shiny walls are to the chip |
| things | 0.05 to 0.9 | guess | the same for furniture and clothes. White cotton was [measured at 0.87](https://pmc.ncbi.nlm.nih.gov/articles/PMC10034426/) (Table 1) |

The chip and the room's light are picked again each trip from the ranges. Each look gets fresh wobble. The offset and gain stay all trip. No paper I found measured how one reading's error follows the last one, so that split is worked out.

## Does it match the published tests?

The published side is measured. Mine is worked out. I ran the first four rows again on 24 December and got the same numbers.

| Test | Off by, on average | Worst |
|---|---|---|
| ST's reach, 3 greys in 3 lights, Table 18 | 7% | 12% |
| Medium mode's 2.90 m limit, ST's Table 5 | 1% | |
| Jans's wobble, 11 spots | 4% | 8% |
| Jans's dark square before a wall, 6 spots | 45 mm | 162 mm |
| Full sun on the wall, PiWars saw 13 cm | 2 cm | |

The wobble and the sunny rows of Table 18 were used to fit it, so those only show the fit is good. The dark rows, the dark square and the full sun weren't. The lab's dark board was sold as 8%, but their own signal says it sends back about 6%, so I used that.

The 162 mm miss matters. With the square half a metre away and filling about half her view, the lab's chip said 1.13 m and mine says 0.97 m. So mine may hear near things a bit too well (guess).

## Where the sources disagree

- **Wobble.** Jans has 1.6 mm at 1 m. Komarizadehasl has about 4.5 mm there and doesn't say which mode. Both are far under the 20 mm we use today.
- **Long or short.** Jans and PiWars read 1 to 2% short. Komarizadehasl reads up to 6% long, which is more than ST allows, so I left that out.
- **How dim is too dim.** ST's own drivers stop at 1.0, Pololu's at 1.5. Hers is Pololu's, so ST's reach table is too kind to her.
- **How wide her view is.** ST says 27 degrees corner to corner. Kolakowski 2018 [measured it narrower](https://doi.org/10.1109/TELFOR.2018.8611932) (Fig. 5). Jans's dark square fits ST's size or up to 20% wider. I use ST's.
- **Best source.** Jans, a reviewed paper in her exact mode and speed, with 500 readings a spot, but one chip. ST's tables are for Long and Short mode at 100 ms. Forum and hobby tests are one person each.

## Against today's sensor, and level against turned

All of this is worked out: pretend flights, never the real Belfy. "Today's sensor" is the race code's at 5284f84. On 24 December I counted every table here again from the saved flights and got the same numbers. I didn't recount the 18% below or the 3D home day above.

I wrote this rule before any flight. Homes 31000 to 31499, each empty (level 0) and furnished (level 9), are 1,000 trips of 180 s. The pilot flies them with her front sensor only, in the judge's "as she is" round.

- Level against turned 45 degrees: all 1,000 trips each way. Each pair has the same home, chip, colors and light.
- Today's sensor against this one, level: the first 200 trips, homes 31000 to 31099.
- A false stop is when she backs off though she could float 45 cm straight ahead and touch nothing.
- I average each home's 2 trips and take the difference. I only say something moved if the 95% range leaves out 0.
- Turning it is worth it only if hard hits go down and floor doesn't.
- The numbers in `sensor.py` don't change after this.

### Should her sensor be turned? No, leave it level

| 1,000 trips each way | Level | Turned | Change |
|---|---|---|---|
| Hard hits | 20 | 16 | -0.004 a trip, +-0.007 |
| Floor | 7.34 m2 | 7.33 m2 | -0.02 m2, +-0.04 |
| False stops | 76 | 80 | +0.004 a trip, +-0.015 |

Nothing moved past chance, so there's no step for John. The practice homes are flat, so this can't rule out a small gain from things above or below her. The 3D day above hints there isn't one.

### Today's sensor against this one

A second helper flew it again on 600 new trips each, homes 34000 to 34299, and was a bit stricter about what counts as a false stop.

| | Today's | This one | Change |
|---|---|---|---|
| False stops, first 200 trips | 173 | 15 | -0.79 a trip, +-0.23 |
| False stops, 600 new trips | 537 | 46 | -0.82 a trip, +-0.15 |
| Floor, first 200 trips | 6.97 m2 | 7.20 m2 | +0.23 m2, +-0.19 |
| Floor, 600 new trips | 7.25 m2 | 7.30 m2 | +0.05 m2, +-0.13 |
| Hard hits, first 200 trips | 0 | 4 | +0.020 a trip, +-0.019 |
| Hard hits, 600 new trips | 1 | 7 | +0.010 a trip, +-0.009 |

What held up: she stops for nothing far less. I first said she sees more floor too, and I take that back. In 300 new homes it was 7.25 against 7.30 m2, a tie. Hard hits went up a little both times, but the counts are tiny. Over the 1,000 level trips above she had 20, about 1 in 50.

| 1,000 looks, 10 in each of the 100 furnished homes | Today's | This one |
|---|---|---|
| Says nothing is there | 76 | 363 |
| Something is inside 0.9 m of her real view (397 looks) and she isn't told | 19 | 45 |
| Something is inside 0.45 m (201 looks) and she isn't told | 10 | 33 |
| Usual wobble | 20 mm | 4 mm |

What today's sensor gets wrong, worst first:

1. **It sees too far.** Something was inside 3 m and the new one heard nothing in 326 of 1,000 looks. Part of that is my guesses about shiny things and weak chips. With a typical chip, office light and light walls it's still 18%.
2. **It reports the nearest thing.** The real chip averages, so near things at the edge get lost.
3. **Its view is too wide.** It uses a round 27 degree cone. In 156 looks that cone met something over 10 cm nearer than her real square view does. That may be why it stops for nothing so often (guess). The race code fixed the width after these flights, in 3ac3a73.
4. **It loses 1 look in 20 at random.** The real chip doesn't, if there's enough light.
5. **It shakes too much.** 20 mm against about 4.

## Glass, mirrors and strong sun

At a window she'd probably fly into the glass (guess): our simulator has no glass or mirrors, I found no measured readings for either, and an ST engineer says [clear glass lets about 95% of the light through](https://community.st.com/imaging-sensors-49/strange-behavior-with-vl53l1x-between-transparent-and-reflective-objects-48279), so she'd hear what's behind it, or nothing. In strong sun ST measured Medium mode reaching 0.76 m, not 2.90 m (Table 5, white card), and our simulator never puts the sun straight on her sensor.

## One bench session, most useful first

Her real sensor, a tape measure, and a log of the reading, the status, the signal and the background light. The log needs a small test sketch, because her firmware only passes on the distance.

1. **An arm at the edge.** Point her at a wall 2 m away. Slide an arm in from the side, 33 cm from her nose, 1 cm at a time. When does she say under 0.9 m, and under 0.45 m? Do it with a white sleeve and a black one, with the board level and then turned 45 degrees. This settles if she can notice people beside her at all.
2. **The dark sofa and black cloth.** Walk her back from each until it's gone. This settles how far she really sees with Pololu's settings.
3. **A plain wall** at 0.5, 1, 1.5, 2, 2.5 and 3 m, 500 looks each. One go gives her own error, her wobble, where Medium mode ends, and if one look's error follows the last one.
4. **The sunny window spot.** The same wall at 1 m, sun on and off.
5. **Window glass and a mirror**, with the motors off. This one only needs the `front` number.
   1. Hold her 1 m from a plain wall and write down `front`.
   2. Hold her 1 m from a window, straight on and then turned a little. Write down both.
   3. Do the same with a mirror. About 1000 means she notices it. 9999, or a lot more than 1000, means she'd fly into it.

## Do the tests catch mistakes?

`plant_mistakes.py` breaks a throwaway copy 43 ways, in her reach, view, second sensor, noise, sun, failed readings, timing and units. On 24 December the 54 tests caught all 43 (measured). It takes about 7 minutes on a busy PC.

## How to plug it in

This was made for the race code at 5284f84. It no longer fits today's (`john/race-ground` at 04bb912): two spots in `fast.py` changed, so those have to go in by hand and every flight number above has to be flown again. The left sensor in it is the one that isn't wired yet.

At 5284f84, it only changes flights with `like_chip` on. With it off, the flights behind the videos still come out the same. With it on, `fast.py` and `real_body.py` still fly alike: all 42 checks in `test_fast.py` pass. In the wider tests, 95 of 96 pass.

Two of the judge's rounds change meaning. "Weak echoes" now means a black thing, not a see-through one. "Lost readings" now does nothing, and that's the one test that fails, because the real chip doesn't lose looks at random. A sunny home would be a truer round, with `env.eye = env.eye._replace(light=50.0)` in `start()`. I haven't tried that line.

```diff
--- a/sim/runs/real_body/real_body.py
+++ b/sim/runs/real_body/real_body.py
@@ -49,2 +49,3 @@
 import pathlib
+import sys
 import zlib
@@ -60,2 +61,5 @@
 
+sys.path.append(str(pathlib.Path(__file__).resolve().parents[1] / "sim_to_real"))
+import sensor
+
 MOVES = ("idle", "forward", "back", "left", "right")
@@ -190,2 +194,4 @@
         self.looks = np.zeros((STACK, len(SLOTS)), np.float32)
+        dice, walls = rng.spawn(1)[0], next((len(h["walls"]) for h in self.homes or () if h.get("map") is self._dmap), 0)
+        self.eye, self.shine = sensor.draw(dice), sensor.shines(dice, walls, len(self.boxes) - walls)
         self.read = self._read()
@@ -248,2 +254,7 @@
     def _look(self):
+        if self.like_chip:
+            nose = self._balloons(self.pos, self.heading)[0]
+            saw = [sensor.look(*nose, self.heading + aim, self.radius, self.room, self.boxes, self.shine, self.eye) for aim in self.aims]
+            seen = [sensor.passed_on(status, max(m + wobble * self.np_random.normal(), 0.0)) for status, m, wobble in saw]
+            return np.where(self.fitted, seen, self.body["sensor_far_mm"] / 1000)
         rng, true = self.np_random, self.gaps()
--- a/sim/runs/real_body/fast.py
+++ b/sim/runs/real_body/fast.py
@@ -18,2 +18,3 @@
 from real_body import BLIND_POWER, BUMP_M, CHANGE_M, DT, FLAP_COST, GENTLE, HIT_COST, MAX_M, SEE_M, SPEED_COST, SUBSTEPS, TICK, TRIP_S, RealBodyEnv, chip, shaken
+from sensor import look, passed_on
 
@@ -77,3 +78,3 @@
         cells, hard, rush, contacts = step(self.np_random, int(action), self.now, self.room, self.boxes, self._floor, self._unseen,
-                                 np.array((*self.physics, *self.trouble, *self.chip), float), self.air_now, self.obs, self.knobs, self.weak, self.like_chip)
+                                 np.array((*self.physics, *self.trouble, *self.chip), float), self.air_now, self.obs, self.knobs, self.weak, self.like_chip, np.where(self.weak, 0.0, self.shine), self.eye)
         self.pos, self.vel, self.heading, self.spin = self.now[:2].copy(), self.now[2:4].copy(), self.now[4], self.now[5]
@@ -155,3 +156,3 @@
 @njit(cache=True)
-def step(rng, move, now, room, boxes, cells, unseen, drawn, draft, obs, knobs, weak, like_chip):
+def step(rng, move, now, room, boxes, cells, unseen, drawn, draft, obs, knobs, weak, like_chip, shine, eye):
     power, stop, escape_ms, escape_power, escape_turn, slow, slow_share, slow_turn, ramp, dropout, noise, far, r, aim, front_ok, left_ok, nothing, quiet_ms = knobs
@@ -227,8 +228,15 @@
         was_read, close_front, close_left, answered = front, math.inf, math.inf, False
-        true_front = sight(px, py, heading, half, r, room, boxes, weak) if front_ok else MAX_M
-        true_left = sight(px, py, heading + math.radians(aim), half, r, room, boxes, weak) if left_ok else MAX_M
+        if like_chip:
+            saw_front, saw_left = look(px, py, heading, r, room, boxes, shine, eye), look(px, py, heading + math.radians(aim), r, room, boxes, shine, eye)
+        else:
+            true_front = sight(px, py, heading, half, r, room, boxes, weak) if front_ok else MAX_M
+            true_left = sight(px, py, heading + math.radians(aim), half, r, room, boxes, weak) if left_ok else MAX_M
         for _ in range(3 - round(clock / DT) % 2 if like_chip else 1):
-            lost_front, lost_left = rng.random() < dropout, rng.random() < dropout
-            front, left = true_front + rng.normal(0.0, noise), true_left + rng.normal(0.0, noise)
-            front, left = MAX_M if lost_front or true_front > MAX_M - 1e-9 else front, MAX_M if lost_left or true_left > MAX_M - 1e-9 else left
+            if like_chip:
+                front = passed_on(saw_front[0], max(saw_front[1] + saw_front[2] * rng.normal(), 0.0))
+                left = passed_on(saw_left[0], max(saw_left[1] + saw_left[2] * rng.normal(), 0.0))
+            else:
+                lost_front, lost_left = rng.random() < dropout, rng.random() < dropout
+                front, left = true_front + rng.normal(0.0, noise), true_left + rng.normal(0.0, noise)
+                front, left = MAX_M if lost_front or true_front > MAX_M - 1e-9 else front, MAX_M if lost_left or true_left > MAX_M - 1e-9 else left
             if broken:
--- a/sim/runs/real_body/test_fast.py
+++ b/sim/runs/real_body/test_fast.py
@@ -203,2 +203,3 @@
         env.room, env.boxes, env.weak, env.trouble = np.array([4.0, 4.0]), np.array(pieces, float), np.zeros(6, bool), env.trouble._replace(broken=0.0)
+        env.shine = np.full(6, 0.8)
         env.now[:6] = [1.99, 1 + env.radius, 0.1, -0.01, 0.0, 0.0]
```
