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

## Round 2: today's simulator

Written 24 December, 17:45, before the card flew any of it.

Since round 1 her simulator changed: she hears what the real chip would, every trip draws its own light, paint and chip, her first look follows every rule, she can turn herself out of a notch, and the way map is fixed. The card has to follow all of it. Moving air stays out.

**Same trips.** `card_check.py` flies at least 1,000 whole trips with the same dice both ways.

- The table above still counts, and her drawn body, light and paint may be off by 0.000000001.
- The 603 trips with one sensor and the 603 with both: nothing over the table in the first 200 moves.
- New: 1,206 whole trips in door school's own homes, with its own draw of bodies, power, light and paint, one sensor and both. The wall pilot flies a third and somebody who mostly goes ahead flies the rest, and both see what she sees. **No trip may go over the table, not even at the end.**
- Those trips only count if she really did things: at least 100 hard hits, 100 new rooms, 1,000 times backing off, 100 times her nose said 0 so long that her flaps stopped, and 500 trips with half a turn.
- The averages over 1,200 other trips may differ by 0.02, like before.

**Same school.** With the same dice, `school.py` on the cores and the school that `make_switch.py` writes have to make the same moves, start the same trips, change lessons in the same round and pass the same trips. What she learns from may be off by 0.0001 and any weight in her brain by 0.00001, after 9 rounds and 3 lessons. That goes for practice from a recording and for practice without one.

**Planted mistakes.** The 6 that got through in round 1 all have to be caught, and the good code has to pass.

**Speed.** One whole real practice run of 30 million decisions, card and cores in turns, every round of every lesson counted, also the slow first ones. **Under 3 times, the card loses.** That counts against `school.py` with the same quick learning, because it's the harder one to beat. `school.py` as it is flies along too, because that's what she practises on today. The plain number goes on this page either way.

### What came out, 24 December, 18:30

**She flies the same. How fast isn't measured yet.** All the numbers here are measured.

- **2,412 whole trips, checked move by move, and none drifted apart.** 1,206 of them follow moves I rolled before, half with one sensor and half with both.
- **Two pilots who see what she sees** fly the other 1,206, with 488 hard hits, 411 new rooms, 8,962 times backing off, 869 times her flaps stopped because her nose said 0, and 877 trips with half a turn. The card counted the same hits and rooms in every trip. Over those whole trips she was never more than 0.0000000002 m off. The biggest gap in the table was 0.00000003, in what the judge is told, and 0.00001 is allowed.
- **1,200 more trips in 1,200 other homes:** 0.2067 hard hits and 0.2183 new rooms a trip, both ways. No trip ended with a different count.
- **8 pieces of practice from one recording:** 603 Belfys, 626 new trips in between, the same dice at the end.
- **The whole school, 9 rounds and 3 lessons:** the same moves, trips and lesson changes, from a recording and without one. Her weights were 0.0000002 off at most, and practice had moved them by 0.02.

**What I brought over from today's simulator**

| change | how I know the card does it too |
|---|---|
| the way map fix | it comes with the map that `flock.py` makes, nothing to change on the card |
| what the real chip hears: 27 lines of sight, light, paint, dust | 6 planted mistakes in it, all caught |
| a chip, light and paint for each trip, with dice of their own | 3 planted mistakes, all caught |
| her first look follows every rule | 1,500 starts, 2 cm from a wall, and 2 planted mistakes, both caught |
| she keeps her turn in a notch | a room with a notch in it, and 1 planted mistake, caught |
| **not on my list:** after half a second of only zeros from her nose, her flaps stop | I found it by reading both side by side. The old nose never said 0. 1 planted mistake, caught |

**The 6 mistakes that got through in round 1**, planted one at a time in a copy, each with a new empty numba folder:

| planted mistake | what the check says |
|---|---|
| the lesson number is frozen in the recording | caught |
| old lessons 3 times in 4, not 1 in 4 | caught |
| the same Belfys always get the old lessons | caught |
| the dice for her moves are rolled once a piece | caught |
| the school never tells the recording that the lesson changed | caught |
| the school learns from every other piece twice | caught |
| nothing planted | passes |

Every one was caught twice, in practice from a recording and in practice without one. All 6 are in `test_card_practice.py` now, so they get planted again on every run.

**A test that needed luck.** `test_no_two_plays_roll_the_same` failed good code with 2 of 6 dice, and with 10 of 20 when I tried more. It looked at the home each Belfy was in, and somebody still on her trip stays in the same one. Now it looks at the home that was rolled for everybody. Good code passes with 20 of 20 dice, and with the same homes every play it fails with 20 of 20.

**What I don't know yet**

- How fast it is on today's simulator. `whole_run.py` measures it.
- If she ends up as good a pilot after a whole day of practice on the card.
- Moving air isn't on the card.

Next, from `sim/runs/door_school`:

    python -m pytest -q test_card_flock.py test_card_practice.py
    python card_check.py
    python card_timing/whole_run.py 30 0 old quick card_play

## Round 1, 24 December, 15:10, on the old simulator

**It passes my rule: 5.4 times as fast, and it needs 3.** It flies like `flock.py` in every check on this page. Nobody practises on it yet: `school.py` isn't changed.

I timed whole practice rounds, taking turns, with the live Blender view paused so it didn't use the card. 6 turns, 24 rounds each, on a busy PC:

| | seconds a round, the middle one | tries a second |
|---|---|---|
| `school.py` as it is | 1.81 (1.48 to 3.39) | 36,000 |
| `school.py` with the quick learning | 1.72 (1.16 to 4.97) | 38,000 |
| the card, how I left it last night | 1.09 (0.60 to 1.87) | 60,000 |
| the card, played back | 0.32 (0.20 to 0.65) | 204,000 |

- **The fair number is 5.4 times**, the card against `school.py` with the same quick learning. Turn by turn it was 3.9 to 8.8 times. Against `school.py` as it is, it's 5.6 times (4.9 to 9.0).
- **On a very full PC it can dip under 3.** I timed 5 more turns of 12 rounds, with all 5 lessons, while other programs filled the PC (100% when I looked). The middle was 4.8 times, but the turns went from 2.4 to 14.9. Single rounds took up to 12 s on the card and 20 s the old way.
- **What made it faster.** The card was never the slow part. The PC handed it about 30,000 tiny jobs a round, one at a time, and stopped to ask questions. Now a whole piece of 64 moves is recorded once and played back as one job. The recording takes about 1 s, once.
- **Learning is one job too.** Her memory used to learn 64 moves one by one. Learning went from 0.68 to 0.15 s a round. For the old way that's a small part of a round, and I can't show it helps: 1.05 times as fast, 0.55 to 1.79 turn by turn.
- **Where the time goes now**, in seconds a round, the middle of 15 rounds each. Every part waits for the card here, so it isn't the same as the table above:

| | `school.py` as it is | with the quick learning | the card, played back |
|---|---|---|---|
| flying and being told | 1.38 | 1.32 | |
| picking moves, new trips, adding up | 0.25 | 0.23 | |
| all of that in one recording | | | 0.15 |
| learning | 0.68 | 0.15 | 0.12 |

- **What limits it now.** In the first lesson, finding a free starting spot. A piece takes 0.75 s there and 0.12 s in the last lesson. In the last lesson a piece and the learning take about the same time, and the PC still hands out the learning in thousands of small jobs.
- **It used 0.3 GB** of the card's memory.

### The big check

`card_check.py` ran on the final code, and the card played every move back from a recording.

- **201 homes, whole trips.** 603 trips with one nose sensor and 603 with both. No trip drifted apart, not even after 10 minutes. In the first 200 moves she was never more than 0.0000000000002 m off. The biggest gap in the whole table was 0.0000000003, in what her brain sees, and 0.000001 is allowed.
- **1,200 whole trips in 1,200 other homes.** 0.1625 hard hits and 0.2225 new rooms a trip, on the core and on the card. No trip ended with a different count.
- **8 whole pieces of practice** in the 201 homes, with 630 new trips in between. The same flying, and the same dice at the end.
- All 38 tests passed. `card_timing/big_check.txt` and `card_timing/rounds_play.txt` have every number.

### Mistakes I planted

- **In the flying:** 21, and the check caught all 21.
- **In the learning:** 7, and it caught all 7.
- **In the recording:** 18, like the same dice every time, the same homes every time, or her old brain. At first the check missed 3. One was the same homes every time, so I made the check stricter, and now it catches 17. The last one is not clearing a count when a lesson changes. That changes nothing, because a trip of the new lesson only starts after another trip ended.
- The good code passed before and after.

### What I don't know yet

- If she ends up as good a pilot after a whole day of practice on the card. Every piece she learns from is checked, but I haven't trained her on both and compared them.
- It can't copy the wall pilot (`--copy`), because that one thinks on the PC. It stops and says so.
- torch says its recordings are new and may change, and the part that builds my card code has no official page. A new torch version means running all of this again.
- One more idea is parked: trying 64 starting spots at once. It makes the first lessons faster, but over whole rounds it went from 0.9 to 1.4 times, so I left it out.

`make_switch.py` holds the lines `school.py` would need. It writes a copy and never touches `school.py`.
