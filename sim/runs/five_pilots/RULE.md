# The rule for the five pilots picture and film

24 December 2026. Written before any of these trips flew. Everything is the simulator.

- **Code.** cross_house.py at 5a2a7d6 (john/cross-a-house), nothing in it changed. Only the list of homes it will open is widened to 44700 to 44799.
- **Pilots, in this order.** Never moves (`still`), random (`random`), old wall pilot (`wall as it was`), fixed wall pilot (`wall`), always forward (`forward`). Nose sensor only (`today`), with the settings already in knobs.json. No tuning.
- **Trips.** 10 minutes, still air, the middle body, uneven timing left on as in part 4. All 5 pilots get the same home, the same start and the same dice for their sensor.
- **Homes.** 44700 to 44799, each flown once by each pilot. The level is 7, 8, 9, 7, 8, 9 and so on, the way cross_house.py deals a small run.
- **The home in the picture and the film.** The first one from 44700 up where at least one pilot reaches a new room in 10 minutes. No swapping it for a prettier one.
- **New rooms.** The rule of part 4: rooms she hadn't been in yet this trip, once her whole balloon is through a door. Wide openings over 1.2 m would be counted apart, and I'll say so if there are any.
- **Hard hits.** The flag cross_house.py saves for every look.
- **The average.** New rooms a trip over the 100 homes, with the 95% range the repo uses (judge.margin).
- **If the program crashes**, I fix it and say so here.
