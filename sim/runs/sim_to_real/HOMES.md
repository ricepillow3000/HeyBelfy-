# Do our practice homes look like real homes to her?

The walls look right. The air was wrong and is fixed here. The doors are still too wide. From a random spot her nose meets something after 1.09 m in our homes, and after 0.93 and 1.04 m in the two real Swiss flats we have (real walls, our furniture).

I counted 500 whole houses (level 9, homes 43000 to 43499) with `count_homes.py`.

| What | Ours | Real | How far off | Matters to her |
|---|---|---|---|---|
| Where air goes | was one straight wind, through every wall and out the other side | around things and through open doors, never through a wall | fixed in `home_air.py` | A lot |
| Air speed | 0.05 m/s in every room | middle 0.053, average 0.072, top 0.57 in 6 homes people lived in. Bedrooms 0.043. Kitchens 0.102, with fans on ([Matthews 1987](https://www.aivc.org/sites/default/files/airbase_2778.pdf)) | right for a bedroom, low for a whole home | A lot |
| Gusts | none | speed wobbles by about a third, in puffs of 1 to 4 s that are 0.2 m wide at this speed ([20 spaces](https://aivc.org/sites/default/files/airbase_2877.pdf)) | left out: she's 0.70 m wide, so small puffs mostly cancel out on her (worked out) | Little |
| Door gap | 0.90 m, always | a bedroom door is most often [30 inches](https://www.marvin.com/blog/best-interior-door-size-for-home), and an open door [takes about 2](https://www.corada.com/documents/24-cfr-100-supp-fhag/requirement-3-usable-doors), so 0.71 m (worked out). Single door holes in the two flats: 0.71 to 0.92 m | 19 cm too wide | A lot. Her balloon is 0.70 m, but she's about 0.81 m with her flaps at rest and 0.90 m while flapping (worked out, PR 277) |
| Doors shut | 0 of 1,500 | 55% of 200 people sleep with the bedroom door shut ([Sharpe 2015, told in Few 2021](https://discovery.ucl.ac.uk/10159931/1/1_C39.pdf)) | missing | Some |
| Windows, mirrors | none | glass is at least 8% of floor area by [code](https://lawfilesext.leg.wa.gov/Law/WAC/WAC%20%2051%20%20TITLE/WAC%20%2051%20-%2051%20%20CHAPTER/WAC%20%2051%20-%2051%20-0303.htm), with exceptions. The two flats have 7 and 8 m of window at her height | missing | Probably a lot. Nobody has tested her sensor on glass |
| Dark or shiny things | none marked | I found no count | unknown | See SENSOR.md on `john/real-sensor` |
| Floor under furniture | 21% | 30 to 32% ([359 US homes, 1976](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir80-2155.pdf)) | a third too empty | Some |
| Things tall enough to touch her | 16% of the floor | I found no count | unknown | Some |
| Bedroom size | 18.1 m2, most from 14.4 to 21.4 | 13.0 to 18.5 m2 in the two flats, 29 m2 for the main bedroom in a new US home ([builders' guesses, 2018](https://www.nahb.org/-/media/224EC507D1B94735B1BDBC6C39B1E8E6.ashx)) | close | Little |

## The air now

`home_air.py` is under 60 lines, and both simulators call the same `wind` in it. Picture a hilly map that is flat 0 at every wall and tall box. The wind across any line is the difference between the hills at its two ends. So no air goes through a wall, every room gets as much as it loses, and open doors let air both ways. The hills slide and change slowly. She feels the average across her whole width.

| Check | Papers | Ours |
|---|---|---|
| Share of readings under 2.5, 5, 10, 15 and 25 cm/s | 30, 48, 76, 90, 97% (Matthews 1987, about 9,640 readings, 6 homes) | 26, 47, 74, 88, 98%, but only when each home's average is drawn from 0 to 14.4 cm/s |
| Air through a wide open door, each way | 59 +-12 m3 an hour between still rooms in a lab ([Apte 2004](https://www.osti.gov/servlets/purl/823921), table 2) | 140 at 5 cm/s, 0.90 m door |
| Still balloon leaves its room in 10 minutes, 0.90 m doors | 5 to 20% (worked out from that lab door and an 18 m2 room) | 11% at 5 cm/s. The old straight wind: 16.5% |

**The match only holds with that draw.** I picked 0 to 14.4 so the average is the paper's 7.2 cm/s. Flown the way we fly her today, our air is calmer than theirs. I read the paper's shares off figure 1 by eye.

| Under | Paper | Drawn 0 to 14.4 | Drawn 0 to 10, today's `TOP_AIR` | Fixed 5 cm/s, today's `MIDDLE_AIR` |
|---|---|---|---|---|
| 5 cm/s | 48% | 47% | 61% | 56% |
| 10 cm/s | 76% | 74% | 87% | 93% |
| 25 cm/s | 97% | 98% | 100% | 100% |

What the chart can't tell us:

- **How fast the air turns.** The meter only heard speed, not direction, and took one reading every 3 to 20 minutes. I looked through a dozen papers and none of them timed it in a home. `TURN_S`, 2 to 10 minutes for each wave to go round once, is a guess. The two ends I can defend: a whirl as wide as a room goes round in about 1 minute at 5 cm/s (worked out), and in one building the big changes in its fan air were [hours apart](https://www.aivc.org/sites/default/files/airbase_3349.pdf).
- **How wide the whirls are.** `WAVE_M` is a guess too. In the same paper, wind at spots over 1.5 m apart had nothing to do with each other.
- **Up and down.** In a real door warm air leaves at the top and cool air comes in at the bottom. Our world is flat, so ours passes side by side. With 1 degree between rooms, air at her height could all go one way at about 8 cm/s (worked out).

### A Belfy who never moves

200 new homes, 46100 to 46299, 10 minutes each, flown in race code 04bb912 with the hook-up below. New rooms are counted like the race counts them.

| Air | Doors | Straight: new rooms | Home air: new rooms | Straight: left her room | Home air: left her room |
|---|---|---|---|---|---|
| 0.05 | 0.90 m | 0.245 +-0.082 | 0.165 +-0.069 | 16.5% | 11.0% |
| 0.05 | 0.71 m | 0.190 +-0.069 | 0.065 +-0.039 | 14.5% | 5.5% |
| 0.10 | 0.90 m | 0.380 +-0.112 | 0.305 +-0.092 | 20.0% | 21.0% |
| 0.10 | 0.71 m | 0.270 +-0.091 | 0.185 +-0.075 | 16.5% | 12.5% |

This table is from the first version, 5fc0882. The next part has the final one.

Always forward, 0.90 m doors: 0.420 to 0.460 at 0.05 m/s, and 0.445 to 0.585 at 0.10. At 0.10 m/s even the Belfy who never moves gets 571 hard hits in the 200 trips, against 21 in the straight wind. Some of those may not be real, see "Not proven".

### How much the turning guess moves the scores

The turning time is a guess. I looked through a dozen papers and none of them timed it in a home. 200 other new homes, 46300 to 46499, 10 minutes, 0.90 m doors.

At 0.05 m/s:

| One turn takes | Never moves: new rooms | Never moves: left her room | Always forward: new rooms | Always forward: hard hits |
|---|---|---|---|---|
| 0.5 to 1 minute | 0.005 +-0.010 | 0.5% | 0.510 +-0.125 | 6 |
| 1 to 2 minutes | 0.065 +-0.037 | 6.0% | 0.550 +-0.121 | 44 |
| 1 to 5 minutes | 0.130 +-0.056 | 10.5% | 0.460 +-0.116 | 78 |
| 2 to 10 minutes, what `home_air.py` uses | 0.155 +-0.061 | 12.5% | 0.530 +-0.128 | 72 |
| Never | 0.170 +-0.065 | 13.0% | 0.455 +-0.123 | 115 |
| Old straight wind | 0.250 +-0.083 | 16.5% | 0.470 +-0.114 | 4 |

At 0.10 m/s:

| One turn takes | Never moves: new rooms | Never moves: left her room | Never moves: hard hits | Always forward: new rooms | Always forward: hard hits |
|---|---|---|---|---|---|
| 0.5 to 1 minute | 0.140 +-0.056 | 12.0% | 187 | 0.565 +-0.134 | 378 |
| 1 to 2 minutes | 0.295 +-0.088 | 21.0% | 379 | 0.470 +-0.122 | 699 |
| 2 to 10 minutes | 0.380 +-0.104 | 24.0% | 600 | 0.525 +-0.124 | 848 |
| Never | 0.255 +-0.083 | 17.0% | 525 | 0.410 +-0.116 | 823 |
| Old straight wind | 0.390 +-0.114 | 20.5% | 22 | 0.520 +-0.132 | 250 |

What this says:

- The fast end matters. If real air turns in a minute or less, a Belfy who never moves almost stays put at 0.05 m/s.
- The slow end hardly matters at 0.05 m/s. Air that never turns scores about the same as 2 to 10 minutes. At 0.10 m/s it may carry her less, but the ranges overlap.
- Always forward finds about as many rooms in every row. The ranges overlap.
- At 0.10 m/s the new air carries a still Belfy about as far as the old wind did, and she hits hard far more. That can come from the air itself or from how it pushes her, so don't trust it until the next part is settled.

To fly it again, copy a worktree of `john/race-ground` at 04bb912 to COPY, put `home_air.py` in its `sim/runs/real_body`, then run these from `home_air_check`. Every row is in `home_air_check/flights.txt`.

```
python plug_air.py COPY
python still_air.py COPY 46300 200 600
```

### Planted mistakes

I planted 16 mistakes in the final `home_air.py`, one at a time, and the 15 tests caught all 16.

It took two rounds. The first round, at 5fc0882, had a wall test that sat too close to its limit. It went off for things that have nothing to do with walls, so it hid two problems:

- "Waves all go one way" changed nothing real. I deleted the code behind it. That was the 17th mistake.
- "Waves mix up x and y" slipped through once I fixed the wall test. It makes the wind blow along one diagonal only. `test_the_wind_can_blow_any_way` is new and catches it.

To run them again, in a throwaway copy of this branch: `python plant_mistakes.py COPY`. It skips the slow still-balloon test, so nobody has checked which mistakes that one catches.

### How to plug it in

This is for `john/race-ground`. I tried these lines on 04bb912 in a throwaway copy. With `real_air` off, its 85 tests in `test_fast.py` and `test_rules.py` still pass. With it on, the slow and the fast simulator stay within 1e-15 m of each other over 12 homes of 90 s. It costs 7% of the speed: 236,000 looks a second without it, 220,000 with it, on one core. The air range stays at the top of `fast.py`, `MIDDLE_AIR` and `TOP_AIR`, and now means the home's average. For the chart's average, `TOP_AIR` would be 0.144.

```diff
real_body.py
+import home_air
 __init__: add real_air=False, and keep it as self.real_air
 reset, after self.draft:
+        self.waves = home_air.draw(rng.spawn(1)[0]) if self.real_air else np.zeros((0, 4))
 step, before the SUBSTEPS loop:
+        if self.real_air:
+            self.blow = np.array(home_air.wind(*self.pos, self.radius, self.clock, self.draft[0], self.waves, self.room, self.boxes))
 _fly:
-        through_air = self.vel - speed * np.array([np.cos(angle), np.sin(angle)])
+        through_air = self.vel - (self.blow if self.real_air else speed * np.array([np.cos(angle), np.sin(angle)]))

fast.py
+import home_air
 reset:
-        self.air_now = np.array([speed, start, *periods, *phases], float)
+        self.air_now = np.array([speed, start, *periods, *phases, *self.waves.ravel()], float)
 step, before go, wait, quiet_s:
+    blow_x, blow_y = home_air.wind(px, py, r, clock, draft[0], draft[6:].reshape(-1, 4), room, boxes) if len(draft) > 6 else (0.0, 0.0)
 step, where ax and ay are set:
-        ax, ay = vx - draft[0] * math.cos(angle), vy - draft[0] * math.sin(angle)
+        if len(draft) == 6:
+            blow_x, blow_y = draft[0] * math.cos(angle), draft[0] * math.sin(angle)
+        ax, ay = vx - blow_x, vy - blow_y
```

## Old, made-up shape

Before this, `swirl=True` gave each room one whirl that turned around every 30 to 120 s. I made that shape up. It blew through furniture, stood still in doorways, and it's deleted now. Its scores, 300 homes flown twice at each speed:

| Air | What | Straight wind | Old swirl | Change |
|---|---|---|---|---|
| 0.05 | Floor seen, m2 | 4.676 +-0.171 | 4.944 +-0.175 | 0.267 +-0.176 |
| 0.05 | Time touching something | 6.2 +-1.1% | 3.7 +-0.9% | -2.5 +-1.1% |
| 0.05 | Hard hits a trip | 0.003 +-0.007 | 0.020 +-0.016 | 0.017 +-0.017 |
| 0.10 | Floor seen, m2 | 4.645 +-0.213 | 5.150 +-0.214 | 0.505 +-0.263 |
| 0.10 | Time touching something | 29.7 +-1.9% | 10.9 +-1.2% | -18.9 +-2.1% |
| 0.10 | Hard hits a trip | 0.140 +-0.041 | 0.997 +-0.124 | 0.857 +-0.127 |

I wrote here that 58% of trips hit hard in "a real kitchen". That was wrong twice. The study's kitchens had fans on. And the swirl's shape made the hits, not the turning. A reviewer flew 200 other homes at 0.10 m/s:

| Air at 0.10 m/s | Trips with a hard hit |
|---|---|
| Straight | 16.5% |
| Old swirl | 63% |
| Old swirl, same speed everywhere | 8.5% |
| Gusts of 4 to 15 s | 0% |
| One windy room | 25.5% |

## Not proven

- How fast real air turns. It's a guess, and it moves the scores a lot. A test at home could time it, for John to say yes to first:
  1. Shut the windows. Trim a balloon with bits of tape until it hangs still at chest height, over a tape cross in the middle of a room.
  2. Film from a shelf. Let the balloon go over the cross, step out, and wait 2 minutes.
  3. Put it back over the cross and do it again, 5 times in all. If it leaves the same way every time, the air keeps its way for 10 minutes. If the way keeps changing, it turns within minutes.

  A ribbon won't do: air at 5 cm/s tilts a strip of tissue by about 1 degree (worked out).
- How wide the whirls are. The same film shows how far the balloon goes before it curves.
- How moving air carries a floating thing. The next part has my two tries.
- Whether she fits a 0.71 m door. The balloon alone has 1 cm to spare, but her flaps stick out past it, to about 0.81 m (worked out, PR 277). Tape-measure her and the doors.
- Doors matter little in 3 minutes: over 60 homes, shutting them all moved floor seen by 0.03 m2. That was a quick look in the straight wind, not a judged run.

## Two tries at letting the air carry her

Today the air only drags her, and slowly: from a standstill in 5 cm/s air she needs over a minute to catch up (worked out from `drag_per_m`). Real air that speeds up or turns also takes a floating thing along ([Maxey and Riley's equation, told in this paper](https://arxiv.org/pdf/2006.16577)). I added that push two ways. Neither is in the code. `john/race-ground` owns this now.

Both add `carry` to her change in speed: `vel += (flap push - drag x |vel - air| x (vel - air) + carry) x DT`. Here `air(spot, time)` is the wind across her width, and `T` is one look, 0.3 s.

| Try | carry | Left her room | Hard hits | Drifted |
|---|---|---|---|---|
| None, like today | 0 | 11.0% | 27 | 8.7 m |
| 1. The change she meets on her own path | `(air(pos + vel x T, now + T) - air(pos, now)) / T` | 7.5% | 28 | 23.6 m |
| 2. The change the air meets on its path | `(air(pos + air x T, now + T) - air(pos, now)) / T` | 18.5% | 165 | 24.0 m |

A Belfy who never moves, 200 homes (46100 to 46299), 10 minutes, 0.05 m/s, 0.90 m doors, race code 04bb912.

Why they differ (worked out, not tested): both start her at a standstill, so there's a gap between her speed and the air's from the first second. In try 1 the carry keeps that gap as it is, and drag slowly closes it. In try 2 the gap also changes by itself wherever the wind changes from place to place, and it can grow. So she cuts across the wind, and meets walls and doors at speed. Try 2 is the one the paper writes, but for things much smaller than the whirls around them, and she isn't small. Things to try first: start her moving with the air, and check what each does when a wall stops her.

## A dataset worth a yes from John

[Swiss Dwellings v3](https://zenodo.org/records/7788422): 45,176 real flats, 932 MB, CC BY 4.0. It would give real door holes, rooms and windows. It has no loose furniture. HM3D has 1,000 scanned homes but is for non-commercial research only. HouseExpo (MIT) lists no doors.

## The rule for the old swirl, written before its flights

Question: back then our air was one straight wind that blows through every wall. Real air turns at walls. Does that change what she does?

- Homes 44000 to 44299, whole houses (level 9), never flown before. I looked at 43000 to 43103 while I chose what to fix.
- Each home flies twice, from the same start, for 180 s: `swirl` off, then on. The simple pilot, her front sensor only, today's `body.json`.
- The main run is at 0.05 m/s of air. It changes what she does if the 95% range of on minus off leaves out 0, for floor seen or for share of time touching something. If it doesn't, I say it doesn't.
- The air she feels must be about as fast both ways, within 0.005 m/s. If it isn't, the test isn't fair and I say so.
- A second run at 0.10 m/s counts hard hits. I report it, but the main run decides.
- The code didn't change after this. It's in git at 179b5ba.
