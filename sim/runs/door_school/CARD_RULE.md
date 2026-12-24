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

## Where this stands, 24 December, 03:10

**Half done. Don't practise on it.** By the rule it isn't worth it yet: 2.1 times as fast, and it needs 3.

| a whole practice round, 9 rounds each, taking turns | seconds | tries a second |
|---|---|---|
| `flock.py` | 2.11 (1.91 to 2.28) | 31,000 |
| `card_flock.py` | 0.99 (0.76 to 1.19) | 66,000 |

- **Where the time goes now.** Flying and telling take about 0.10 s a round, against 1.3 to 1.7 s on the core. The rest is learning (0.3 to 0.4 s), her brain picking moves (0.1 to 0.3 s) and starting new trips (0.13 to 0.26 s).
- **The next thing to fix.** After every move `begin()` stops and waits to ask the card if anybody got stuck. Asking once a round should save most of the 0.13 to 0.26 s. I haven't tried it. That alone may not reach 3 times.
- **It used 0.3 GB** of the card's memory.
- **What matched so far, inside the limits above:** 60 middle bodies, 90 drawn ones and 60 mixed ones with both sensors, in 30 homes, for 60 to 100 moves, with new trips in between. Late and lost moves, missed and noisy readings, the cone and the folding flaps were on.
- **Planted mistakes:** the check caught the first 20 of 21, and passes without them. The last 3 of the 26 tests (one mistake, never moving, a home that's too tight) hadn't finished, so they aren't proven.
- **Not done yet:** the full 201 homes with 402 drawn bodies for 200 moves, whole 10 minute trips, and the averages over 1,200 trips.

Next, from `sim/runs/door_school`:

    python -m pytest -q test_card_flock.py
    python card_timing/make_switch.py
    python card_timing/round.py 3 5

`make_switch.py` holds the lines `school.py` would need. It writes a copy and never touches `school.py`.
