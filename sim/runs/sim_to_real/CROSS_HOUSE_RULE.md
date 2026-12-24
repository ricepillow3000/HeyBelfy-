# Can Belfy cross a house? The rule, written before the flights

23 December 2026. Everything here is the simulator. She has never flown.

## Part 1: how far her parts get her today

- **Body.** The simulator that acts most like her real chip (`fast.py` with `like_chip=True`), one 36 inch balloon, one distance sensor on her nose. No second sensor, no turn sensor.
- **Two kinds of air and push.** "Drawn" picks her push, drag, turning, Wi-Fi delay and air again every trip from the guess ranges in `body.json`, because nobody has measured them. That's the main number. "Middle" uses the middle guesses.
- **Players.** The simple pilot, the careful robot vacuum pilot, the saved brain hb399b_t1 and random moves. Every player gets the same home, the same start and the same air.
- **Trips.** 10 minutes each. 100 homes at level 7 (40000 to 40099), 100 at level 8 (41000 to 41099), 100 at level 9 (42000 to 42099), and 50 trips in each of the 2 real apartments, with start dice 40000 to 40049. They fly once. If the program crashes, I fix it and say so.
- **What counts as a door.** Her whole body is through it and in the next room. Coming back out counts again. Dithering in the doorway counts nothing. The two hallway pieces in a level 9 home are one room. Two of the real apartments' doorways are wide openings (1.75 m and 4.2 m) and they count too.
- **What I count.** Rooms seen (the first one counts), trips with at least 1, 2 and 3 doors, trips that come back to the first room, hard hits (over 0.06 m/s, the same as every other score), and stuck minutes (she never gets 25 cm from where she began that minute).
- **Ranges.** 95% everywhere. Two players differ only if the 95% range of the gap between them, trip by trip on the same homes, leaves out zero.
- **What I already saw.** 60 throwaway homes (43000 to 43059) to check the counter. Nobody got through more than 0.32 doors a trip, and random moves did as well as anyone.

## Part 2: her own parts, on the fixed body

Written on 23 December, after part 1 flew and before any trip below did. Part 1 used a sensor cone that was too wide: 27 degrees side to side. ST's 27 is corner to corner, so it's about 19. Every trip below flies the fixed body, commit 3ac3a73 on john/race-ground. Its reviewer hadn't signed it off when I wrote this.

- **Homes nobody has flown.** 100 at each of level 7, 8 and 9 (40100 to 40199, 41100 to 41199, 42100 to 42199), and 50 trips in each of the 2 real apartments, start dice 40100 to 40149. Flown once.
- **Her parts.** Her nose sensor alone, and her nose sensor plus the planned second one 28 degrees to her left. Nothing else is in the main table.
- **Players.** Simple, careful, hb399b_t1 and random, as in part 1. Then three methods I picked from the reading: "look" turns all the way round, remembers how far each way is clear and heads for a gap she fits through. "Longest" does the same but only takes the clearest way. "Wall" keeps a wall on her left.
- **Tuning.** Every method and every idea in part 3 gets the same 40 tries on the same 60 homes nobody is scored on (43100 to 43159), 10 minute trips. Best is doors a trip minus half her hard hits. What it settled on is in `knobs.json`, pushed before the flight.
- **The question.** Does it beat random? The gap is trip by trip on the same homes and the same sensors, at 10 minutes. It counts only if its 95% range is above zero. My pick is the method with the best tuning score on her own parts, named in the line at the bottom before the flight. Six gaps can look good by luck now and then, so only my pick is the answer and the rest are hints.
- **Time.** Trips are 50 minutes, and I read the score at 5, 10, 20, 30, 40 and 50. Her battery should last about 37 minutes of flapping, 24 to 49. That's worked out from datasheets, not measured. The battery never runs flat in these trips.
- **Bodies.** Only the drawn ones, picked again each trip from the guess ranges. The middle body said the same thing in part 1.

**Why a trip failed.** For every trip with no door in the first 10 minutes, the first of these that's true:

1. Backed off: her reflex pushed her away with her skin within 0.45 m of a door and her nose pointing through it.
2. Missed it: her skin got that close to a door and she never went through.
3. Stuck: 5 or more of the 10 minutes were stuck.
4. Never went for it: she never flew forward for 5 seconds with her nose pointing through a door.
5. Circled: she flew at a door for 5 seconds and turned off before she got there.

## Part 3: ideas, not on her list

- **No new part.** A smaller safety reflex (0.15 m, not 0.45 m), and a narrower beam from the nose sensor (14 degrees side to side, reads 2.54 m).
- **New parts.** A turn sensor (0.6 g). An 8x8 distance sensor in place of the nose sensor (0.5 g). Both (1.1 g). Both with the smaller reflex. The planned second sensor plus the turn sensor (3.0 g), or plus a third one 28 degrees right (4.8 g).
- **What they read.** The 8x8 has 8 columns across 45 degrees side to side and reads 2.6 m, ST's lowest number for a white wall in the dark. The turn sensor is wrong by a steady 0.2 degrees a second or so, plus shaking. The extra beams lose 5% of their readings and shake by 2 cm, like her nose sensor. Her reflex keeps using her real sensors.
- **One brain.** The look brain flies all of them on the same homes, so each idea changes one thing.
- **A gain** is doors a trip at 10 minutes minus the look brain's doors with her nose alone, trip by trip. It counts only if its 95% range is above zero. Doors a gram is the gain over the board's weight from the seller's page, without wires.
- **How far she could get.** One pilot is told the map, where she is and how fast she goes, in the same body. It's slow to run, so it flies 1 practice home in 5 for 10 minutes. If it does no better, her body is the limit and no sensor helps.
- **The test meant to break it.** The 8x8 with the turn sensor flies again reading only 1.1 m, ST's number for daylight, with no new tuning.
- **What I'll recommend.** The part with the most doors a gram, if its gain counts in the practice homes and isn't below zero in the real apartments. If none does, I'll say buy nothing. A part that adds hard hits gets that said next to its name.
- **What I already saw.** Only throwaway homes, 43000 to 43219, on the old wide cone. The told pilot got through 4.7 doors a trip on 15 of them. In rough versions of the look brain on 60 of them, the 8x8 with the turn sensor did best, at 0.7 to 0.9 doors, against 0.2 for today's parts.

**My pick, named before the flight:** the wall method with her nose alone. Tuning scores on her own parts, all within luck of each other: wall 0.39, longest 0.38, look 0.33 with her nose alone. With the second sensor: longest 0.29, look 0.23, wall 0.23.

## Part 4: her newest body, and new rooms as the score

Written on 24 December, after parts 1 and 2 flew. The wall method won part 2 with her nose alone, and the planned left sensor lost. Another helper flew the win again, got the same 200 of 200 rows, and we found 6 things to fix:

1. **It's 2 real apartments, not 100.** I flew 50 starts in each. They're the only 2 on this PC. Each one gets its own row, with a range that's only about where she starts. 2 apartments can't tell us about real homes in general.
2. **The score is new rooms.** That's rooms she hadn't been in yet this trip, once her whole body is through the door. Going back through a door counts nothing.
3. **Wide openings are told apart.** Anything over 1.2 m isn't a test of finding a door. That's 1.75 m and 4.2 m in site210, and 1.4 m in site85.
4. **Uneven timing.** 1 look in 10 takes twice as long, so she keeps doing what she did, and every move lands sooner or later than the last. Her brain doesn't know. Those sizes are my guess.
5. **Still air.** In the old wind, a Belfy who never moved drifted into 0.19 new rooms a trip, and random got 0.23. So the wind did most of the work. Here the air is still, and never moving must get exactly 0. Every table has a row for it.
6. **The pilot's idea of her body was old.** On this body half a turn takes 43 seconds on the middle body and about 40 on drawn ones. The old wall pilot thinks it takes 22, so it stops turning halfway. The new one thinks 39. A test now checks this.

- **Body.** Commit 04bb912 on john/race-ground. Her flaps drag as she speeds up and fold one way. Two kinds: the middle body, and drawn bodies, picked again every trip from the guess ranges. The drawn ones give the answer. No reviewer had signed it off when I wrote this.
- **Homes nobody has flown.** 40700 to 40899, 41700 to 41899, 42700 to 42899, and start dice 40700 to 40749 in each real apartment. That's 600 practice homes, and 2 apartments with 50 starts each. Each method flies them once, and its settings get pushed before it flies. I skipped 40200 to 40699 because other helpers have used some of them.
- **Time.** 37 minutes, about one battery. I read the score at 10, 20 and 37 minutes. The answer is the one at 37.
- **The one to beat is always forward.** It just flies ahead, and her own reflex turns her at walls. Never moving, random, simple, careful and the saved brain fly too.
- **Tuning.** 40 tries for each method on homes 43100 to 43219, 37 minute trips, still air. Best is new rooms minus a tenth of the hard hits.

Each gap is trip by trip on the same practice homes. It counts only if its 95% range is above zero.

1. **The race.** The new wall pilot against always forward, nose alone, drawn bodies, still air. If it doesn't win, nobody copies it, and always forward stays the one to beat. The old wall pilot ("wall as it was", nothing changed since part 2), random and never moving fly the same homes.
2. **Was the old idea of her body the problem?** The new wall pilot against the old one. If the range has zero in it, that wasn't it.
3. **Does steering straight by the left sensor help?** "Hug" curves along the wall by what the left sensor reads and never stops to peek. Against the better of the new wall pilot and always forward with her nose alone, because the left sensor weighs 2.4 g and her nose is already there.
4. **Does a smaller stop distance at doors help?** "Door" is the wall method until something is right in front of her. Then she turns all the way round, picks a gap, flies through it and goes back to the wall. "Door reflex" lets her get within 0.15 m, not 0.45, only while she flies at a gap whose two sides she has seen, and only slower than 4.5 cm/s by her own guess. Against the same method with her normal reflex. Her real chip can't do this today. It would take new firmware, and that's John's call.
5. **Does timing one turn help?** "Timed" means someone times one full turn and one straight flight first, so she knows her own numbers to within 10% or so. Free, and it weighs nothing. The wall method with it, against without.

With 5 questions, about 1 time in 8 one of them looks good by luck. So a yes also needs to not point the other way in both apartments, and its hard hits get said next to it.

**The ideas from part 3** fly on this body and these homes too, tuned the same way. The look method flies them all, and the turn sensor flies with the wall method as well.

- **A gain** is new rooms at 37 minutes minus the best way she has for free, which is always forward or the new wall pilot, whichever scores higher here. A part that only helps a weaker method isn't worth its weight.
- **What I'll recommend.** The part with the most new rooms a gram, if its gain counts. If none does, I'll say buy nothing.
- **The told pilot** flies 1 practice home in 5, to show how far this body could go if she knew everything.
- **The test meant to break it.** The 8x8 with the turn sensor flies again reading only 1.1 m, with no new tuning.

**What I already saw.** Only homes 43000 to 43999, to fix the code and tune. Tuning scores in still air: the new wall pilot 0.83, hug with both sensors 1.08.

**After this.** The air of a real home is being built on john/real-homes. When its review passes, the same table flies again in that air, in homes nobody has flown, named before it starts. Until then, nothing here says what she'd do in moving air.

**The picture for John.** *(Dropped at 02:45. Another helper makes it.)* *(Dropped at 02:45. Another helper makes it.)* *(Dropped at 02:45. Another helper makes it.)* Her path for always forward, the new wall pilot and never moving, from the saved trips on drawn bodies. The home is the first practice home in the race's file where any of the 3 got into a new room. Same start, same body. I wrote this while the race was still flying, before I saw any of it.

## Part 4's answer

**Partly done.** The drawn bodies decide the race, and they're done. I stopped the middle body at 03:07 because the PC was too busy. The script only saves at the end, so there are no middle body rows at all. The second command under "Fly it again" does the whole run.

**On drawn bodies the new wall pilot beat always forward by the rule, but only over a whole battery.**

| New wall minus always forward, drawn bodies | New rooms by 10 min | New rooms by 37 min | Hard hits by 37 min |
|---|---|---|---|
| 600 practice homes | -0.02 (-0.07 to +0.04) | **+0.15 (+0.08 to +0.23)** | -1.25 (-1.48 to -1.01) |
| site210, 50 starts | +0.32 (+0.10 to +0.54) | +0.36 (+0.19 to +0.53) | -1.76 (-2.86 to -0.66) |
| site85, 50 starts | -0.18 (-0.36 to +0.00) | -0.18 (-0.46 to +0.10) | -0.72 (-1.24 to -0.20) |

The ± is the 95% range.

**By 10 minutes**

| Homes | Player | New rooms, drawn | Hard hits, drawn |
|---|---|---|---|
| 600 practice homes | Never moves | 0.00 ±0.00 | 0.00 ±0.00 |
| 600 practice homes | Random | 0.19 ±0.04 | 0.02 ±0.02 |
| 600 practice homes | Always forward | 0.38 ±0.05 | 0.45 ±0.09 |
| 600 practice homes | Old wall | 0.29 ±0.05 | 0.11 ±0.04 |
| 600 practice homes | New wall | 0.36 ±0.05 | 0.09 ±0.04 |
| Apartment site210, 50 starts | Never moves | 0.00 ±0.00 | 0.00 ±0.00 |
| Apartment site210, 50 starts | Random | 0.22 ±0.14 | 0.02 ±0.04 |
| Apartment site210, 50 starts | Always forward | 0.54 ±0.20 | 0.50 ±0.30 |
| Apartment site210, 50 starts | Old wall | 0.30 ±0.16 | 0.08 ±0.09 |
| Apartment site210, 50 starts | New wall | 0.86 ±0.22 | 0.12 ±0.12 |
| Apartment site85, 50 starts | Never moves | 0.00 ±0.00 | 0.00 ±0.00 |
| Apartment site85, 50 starts | Random | 0.18 ±0.11 | 0.00 ±0.00 |
| Apartment site85, 50 starts | Always forward | 0.72 ±0.22 | 0.34 ±0.23 |
| Apartment site85, 50 starts | Old wall | 0.30 ±0.17 | 0.08 ±0.08 |
| Apartment site85, 50 starts | New wall | 0.54 ±0.18 | 0.00 ±0.00 |

**By 37 minutes**

| Homes | Player | New rooms, drawn | Hard hits, drawn |
|---|---|---|---|
| 600 practice homes | Never moves | 0.00 ±0.00 | 0.00 ±0.00 |
| 600 practice homes | Random | 0.45 ±0.06 | 0.07 ±0.04 |
| 600 practice homes | Always forward | 0.67 ±0.06 | 1.53 ±0.29 |
| 600 practice homes | Old wall | 0.74 ±0.07 | 0.36 ±0.13 |
| 600 practice homes | New wall | 0.83 ±0.07 | 0.29 ±0.12 |
| Apartment site210, 50 starts | Never moves | 0.00 ±0.00 | 0.00 ±0.00 |
| Apartment site210, 50 starts | Random | 0.52 ±0.20 | 0.02 ±0.04 |
| Apartment site210, 50 starts | Always forward | 0.94 ±0.21 | 2.12 ±1.43 |
| Apartment site210, 50 starts | Old wall | 0.98 ±0.23 | 0.24 ±0.23 |
| Apartment site210, 50 starts | New wall | 1.30 ±0.20 | 0.36 ±0.36 |
| Apartment site85, 50 starts | Never moves | 0.00 ±0.00 | 0.00 ±0.00 |
| Apartment site85, 50 starts | Random | 0.50 ±0.22 | 0.00 ±0.00 |
| Apartment site85, 50 starts | Always forward | 1.22 ±0.31 | 0.76 ±0.51 |
| Apartment site85, 50 starts | Old wall | 0.70 ±0.27 | 0.14 ±0.15 |
| Apartment site85, 50 starts | New wall | 1.04 ±0.30 | 0.04 ±0.08 |

**What it means**

- **It's a small win.** About 1 more new room every 6 or 7 trips, and 5 times fewer hard hits. At 10 minutes it's a tie. In site85 she found fewer rooms than always forward, with zero in the range.
- **Most of the win is in the 3 room homes** (+0.27 ±0.15). In 2 room homes it's +0.07 ±0.07, and in 4 room homes it's +0.12 ±0.17, so on their own those two don't settle it. I split it this way after I saw the scores.
- **She's still bad at this.** The new wall pilot got into no new room at all in 44 of 100 practice trips, a whole battery each.
- **New wall beat old wall, just.** +0.08 at 37 minutes (+0.003 to +0.16), so don't lean on it. Two things changed at once, her idea of her body and the settings I tuned with it. I can't say which one did it, so question 2 is still open.
- **The new wall pilot gets told the middle of the guess ranges.** If the real Belfy turns out far from the middle, expect less than this.
- **The old wall pilot didn't beat always forward.** +0.07 at 37 minutes, with zero in the range, and it lost at 10 minutes (-0.09, -0.14 to -0.03).
- **Never moves got exactly 0 in every home**, so none of these rooms came from the air.

Rooms through openings over 1.2 m aren't in these numbers. In site210 they add 0.60 for new wall and 0.58 for always forward. In site85 they add 0.22 and 0.24.

**What it doesn't show.** Nothing here has flown on the real Belfy. The simulator is flat, the air is still, and her body's numbers are guesses. It counts her 70 cm balloon, but another helper worked out that she's 90 to 96 cm wide while she flaps, and every practice door is 90 cm. 2 apartments say nothing about homes in general. Another helper is flying the race again on their own homes, and that answer isn't in yet.

**Fly it again**, from the top of the repo:

```
python sim/runs/sim_to_real/cross_house.py drawn.csv --players still random forward "wall as it was" wall --senses today --skip 700
python sim/runs/sim_to_real/cross_house.py middle.csv --players still random forward "wall as it was" wall --senses today --skip 700 --middle
python sim/runs/sim_to_real/cross_house.py sim/runs/sim_to_real/race_drawn.csv --table
```

**Not flown:** questions 3, 4 and 5, and every idea from part 3. Two of their settings are saved: hug with both sensors, and the timed turn.

## Part 5: the left sensor, on its own homes

**Waiting for the morning. Nothing in this part has flown.**

**Waiting for the morning. Nothing in this part has flown.**

**Waiting for the morning. Nothing in this part has flown.**

Written on 24 December, while part 4's race was still flying. The second sensor is bought (2.4 g, weighed) but not wired. On the tuning homes, hug scored 1.08 and the new wall pilot 0.83. That's only a hint, because hug's settings were picked on those same homes.

- **Homes nobody has flown.** 40900 to 40999, 41900 to 41999, 42900 to 42999, and start dice 40900 to 40949 in each of the 2 apartments. None of them are in the race. Flown once.
- **Same as part 4.** Commit 04bb912, still air, uneven timing, 37 minutes, new rooms. Drawn bodies give the answer, and the middle body flies too.
- **Who flies.** Hug with both sensors. With her nose alone: always forward, the new wall pilot and never moving. Always forward with both sensors flies too, to tell what the sensor does from what the steering does.
- **The question.** Does hug with both sensors beat the better of always forward and the new wall pilot with her nose alone? "Better" is whichever got more new rooms in part 4's race on drawn bodies. Yes only if the 95% range of the gap, trip by trip in the practice homes at 37 minutes, is above zero. Its hard hits get said next to it.
- **What would prove the hint wrong.** A range with zero in it. Then I'll say the second sensor isn't worth wiring for finding rooms.
- **Also here, not in the race's homes:** part 4's questions 4 and 5, and the ideas. Their settings get pushed before they fly.

**The commands for part 5**, from the top of the repo:

```
python sim/runs/sim_to_real/cross_house.py left.csv --players hug forward --senses second --skip 900 --each 100
python sim/runs/sim_to_real/cross_house.py nose.csv --players still forward wall --senses today --skip 900 --each 100
python sim/runs/sim_to_real/cross_house.py left.csv nose.csv --table
```

Fly the first 2 again with `--middle` and new file names for the middle body.

## Part 6: which half of the new wall pilot helped?

**Waiting for the morning. Nothing in this part has flown.** Written on 24 December, after part 4's race.

The new wall pilot got 2 changes at once: her new body numbers, and settings tuned with them. So 2 mixed pilots each get only one of them.

| Pilot | Body numbers | Settings |
|---|---|---|
| wall | new | new |
| wall, new numbers | new | old |
| wall, new settings | old | new |
| wall as it was | old | old |

- **Homes nobody has flown.** 70000 to 70799, 71000 to 71799 and 72000 to 72799. Drawn bodies, still air, 37 minutes, new rooms, the same as part 4. That's 2,400 homes, because the gap in part 4 was only 0.08 and 600 homes barely showed it.
- **Did the settings help?** Yes if "wall, new numbers" scores below wall and the 95% range of the gap stays below zero.
- **Did the body numbers help?** Yes if "wall, new settings" scores below wall in the same way.
- **If both ranges have zero in them,** I'll say we can't tell.

```
python sim/runs/sim_to_real/cross_house.py which.csv --players still forward wall "wall, new numbers" "wall, new settings" "wall as it was" --senses today --start 70000 --each 800
```

The answer is in the last table it prints, "new rooms gained over wall, today by 37 min".
