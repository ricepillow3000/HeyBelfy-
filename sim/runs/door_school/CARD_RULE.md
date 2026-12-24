# Flying the flock on the graphics card: the rule

24 December 2026, written before the card flock flew once. All of this is the simulator.

**The question.** Can `card_flock.py` fly the same Belfys as `flock.py`, much faster?

## What the old way costs

One practice round is 65,536 tries: 1,024 Belfys, 64 moves each. I timed 5 rounds of `flock.py` on one core of the full PC, random moves, still air, homes 46500 to 46529, lesson 3:

| | seconds a round |
|---|---|
| moving her body, and her nose sensor | 1.10 to 1.47 |
| what the judge is told (48 numbers) | 0.20 to 0.28 |
| new trips, 242 to 286 of them | 0.05 to 0.07 |
| all of it | 1.35 to 1.81 |

## Worth it or not

- A whole practice round counts, not only the flying: she picks moves, flies, gets told, starts again and learns, with the settings in `school.py`.
- Both ways take turns, one after the other, so they meet the same busy PC. At least 5 rounds each. The middle one counts.
- **Under 3 times as many tries a second, I delete it.**
- It may use at most half of the card's memory.

## Same flying or it doesn't count

- Both get the same dice, the same home, the same moves and the same body, and start each trip by themselves.
- 201 made-up homes (seeds 10000 to 10066, levels 7, 8 and 9), three trips in each: one with the middle body and two with a drawn one, so 402 drawn bodies. Still air, 0.71, 0.80 and 0.90 m doors, power from 60% to all of it.
- With everything `flock.py` turns on: moves that land late or never, missed and noisy readings, a sensor cone, folding flaps, her reflex. `flock.py` never turns on a frozen or broken sensor, weak flaps, an empty battery or walls without an echo, so the card can't fly those.
- After every move, for the first 200 moves (4 minutes) of every trip:

| | may be off by |
|---|---|
| where she is | 0.000001 m |
| which way she points | 0.000001 rad |
| how fast she flies and turns | 0.000001 m/s and rad/s |
| what her nose reads | 0.000001 m |
| pay | 0.000001 |
| the 48 numbers | 0.00001 |
| hard hits, new rooms, the end of the trip | 0 |

- Then I fly on for the whole 10 minutes and say how many trips drift apart, and why.
- Then 1,200 whole trips in 1,200 other homes (seeds 10100 to 10499, 3 levels each). The average new rooms and hard hits a trip may differ by 0.02 at most.
- A Belfy who never moves gets exactly 0 new rooms.
- I plant at least 6 mistakes in the card's flying. The check must catch every one, and pass without them.
