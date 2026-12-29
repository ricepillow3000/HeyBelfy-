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
