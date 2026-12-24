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

Part 3's rule, for the ideas, goes under this line before any idea flies in the homes above.
