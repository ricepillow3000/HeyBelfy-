# The brain race

Goal: pick Belfy's best flying brain before her real parts arrive. Written 23 December 2026. Nothing here is trained yet. Every score is from the simulator, and she has never flown.

## 1. What she can do and sense

- **Today** (`real_body/body.json`): one distance sensor on her nose. No flaps, balloon or battery yet.
- **Full parts list** (`hardware/prototype-1/parts-and-weight.md`): a second distance sensor 28 degrees to her left, 4 flaps and one 36 inch balloon. She can go forward, back and turn, but not up or down.
- **Never:** she can't feel her speed, or see behind her or to her right.

Where the simulator may be wrong, worst first. The number is the simple pilot's hard hits a trip in a furnished home, normally 0.05 (`saved/knobs_out.txt`).

1. Weight. Up to 0.1 g off, she keeps her height for 20% of a trip. No brain fixes that. Trim her before each flight.
2. Room air at 0.15 m/s: 1.68. Don't fly in that.
3. Her push, which nobody has measured. At the strong end of our guess: 0.67.
4. Strong sun, which cuts her sight to 0.76 m: 0.29.
5. No left sensor: 0.13.
6. One bad reading in 100. She sees 7.60 m2 of an empty room, not 10.93.

A brain for the real Belfy has to practise with 3, 4 and 6 changing every trip. Gap 5 gets its own half of the race.

## 2. Best scores today

Floor seen in a 3 minute trip, empty room then furnished home. The first three are fair to compare: same 600 homes, same body (`saved/chk2.txt`). `saved/` holds last night's outputs, which were only in a temp folder.

- **Best trained brain, "t1".** Front sensor only: 7.11 and 4.49 m2, 1 and 3 hard hits. Both sensors: 8.14 and 4.73 m2, 0 and 4 hits. It's only on the desktop PC, in `notes-1223/models/hb399b_t1.zip`.
- **The brain in the repo.** Front only: 6.13 and 4.00 m2, 0 and 1 hits. Both: 6.89 and 4.52 m2, 8 and 6 hits.
- **Best hand rule, the simple pilot.** Both: 10.46 and 5.49 m2, 12 and 17 hits. It sees the most floor and bumps too much.
- **The pilot, front only.** 11.02 and 6.04 m2, 5 and 18 hits on 120 other homes I flew today. The repo's brain on those: 6.21 and 3.77 m2, no hits (`practice.csv`).
- **Sealed homes, front only.** The repo's brain saw 6.43 and 3.83 m2, random moves 6.08 and 3.86 (`real_body/one_eye/valid_one_eye.txt`). So in a furnished home it's barely better than random. Over 1,200 practice homes each, a second check found 0.07 m2 more floor, somewhere from 0.01 to 0.13.

Don't compare these with `valid_28in.txt` or `valid_twin28.txt` (other balloons), PR 230 (left sensor at 45 degrees) or `saved/c6b.txt` (scored on the homes that picked it).

## 3. The methods, in the order I'd bet

Nobody passes every line in part 4b today, and t1 comes closest. So this order is a bet.

| Method | Why it fits her | What others measured | To build, and time a run |
|---|---|---|---|
| 1. **Remembering pilot.** From her last 19 seconds, a small memory network guesses her speed and the walls she can't see. The simple pilot steers with that | Fills in the missing sides and speed | A [walking robot](https://ar5iv.labs.arxiv.org/html/2202.05481) that guessed its speed stayed up 86 s on rough ground, against 25 s. Weak: simulated, with legs and motion sensors | The guesser. 5 to 15 min (guess) |
| 2. **Tuned pilot, the cheap baseline.** Try hundreds of settings, keep the best | Already sees the most floor | [Random search](https://ar5iv.labs.arxiv.org/html/1803.07055) learned to walk in about 70% of 100 runs. Weak: 20% on one task | Finish `evolve.py` from john/household-brain-prototype-1. 5 min (guess) |
| 3. **Leashed copy.** A small network copies the pilot, then practises and pays for straying | With no leash, practice took our copy from 10.72 to 9.54 m2 (`saved/t3.txt`) | [Staying close](https://ar5iv.labs.arxiv.org/html/2402.02868) solved a robot arm job in 80% of runs. Weak: simulated | The leash. 14 min (from `saved/t1.txt`) |
| 4. **Memory from zero.** Trial and error with memory, no pilot | The pilot can't hold it back | A [blimp](https://ar5iv.labs.arxiv.org/html/2203.05360) gained 47% with memory, 33% without. Weak: simulated, one real flight. [Elsewhere](https://ar5iv.labs.arxiv.org/html/2303.01859) networks without memory won most finding-the-way tasks | Little, the tool is installed. 30 to 60 min (guess) |

Sounds good, doesn't fit:

- Copying a teacher that sees everything. She'd copy moves she can't explain. On [one hard task](https://ar5iv.labs.arxiv.org/html/2007.12173) copying worked 14% of the time, plain practice 32%.
- Big networks or camera brains. She gets two numbers a look.
- Learning from zero on the real Belfy. 10 million moves is 35 days in the air.

## 4. Race rule 2 (a draft)

Written 23 December 2026, before any race run. Only test runs of the trainer had flown. The rounds were added on 24 December 2026, still before any race brain flew them.

Rule 1 paid almost nothing for doors. Half its homes were one empty room, and a pilot only flew about 3.9 m in 3 minutes. Perfect routes that long see 7.1 m2 with doors and 6.9 without. Another helper worked that out.

- **Homes.** Furnished ones with doors, nothing else.
- **Trips.** 10 minutes.
- **Main score.** New rooms entered in a trip, with her whole body. The room she starts in doesn't count, and neither does going back.
- **The round that decides: `still air`.** The air doesn't move, so every new room is her own work. A Belfy who never moves gets exactly 0 there, and if she doesn't, the round is broken and nobody wins.
- **The rounds she must also pass**, because real homes have moving air:
  - `as she is`, the middle body in moving air: she may not find fewer rooms than random. We count the gap home by home, and she fails if its whole 95% range is below zero. She also has to pass the safety line.
  - `wrong body`, drawn bodies in moving air: the safety line.
  - The other rounds in `judge.py` are flown and printed, but nobody fails on them.
- **Second score.** Floor seen.
- **To win.** In still air, more rooms than random, than always forward and than t1, in the same homes. Each gap, home by home, needs its whole 95% range above zero.
- **Safety.** A hit is hard above 6 cm/s. There are two lines, and every table prints the plain number of hard hits, and of soft touches in 100 trips.
  - Middle body: at most 20 hard hits in 1,200 trips, in `still air` and again in `as she is`. That's the same rate as before: 6 in 1,200 trips of 3 minutes is 1 in 600 minutes, and 1,200 trips of 10 minutes is 12,000 minutes.
  - Drawn bodies in moving air (`judge.py`'s "wrong body" round): no more hard hits than the safer of random and t1, in the same homes with the same sensors. We count the gap home by home, and she fails if its whole 95% range is above zero. With 1,200 trips, a brain that hits up to about 40 to 50 times more than that in 1,200 trips can still pass. Today the safer one is random with only her nose, and t1 with both sensors.
- **Picking each run's best save**, the same for every method, on 400 homes, in `still air` and in `as she is`. Of the saves with at most 6 hard hits in each (the same rate), keep the one that enters the most rooms in still air. If none has 6 or fewer, keep the fewest hits, then the most rooms. Fewest hits first was a bad rule: it kept a slow pilot with 0 hits and 5.30 m2 over one with 1 hit and 6.90.
- **Ties.** A gap between two methods that's smaller than twice the run-to-run spread is a tie. 5 runs catch a gap of one spread only 27% of the time ([Colas and others](https://ar5iv.labs.arxiv.org/html/1904.06979)).
- **Sealed homes 2000 to 2199 stay closed.** Zero hard hits there is still John's rule.
- **Floor numbers to beat.** None yet. We set them once a brain can learn doors at all, and another helper tests that first. `judge.py` changes after that test too.

What today's players do in moving air (`saved/rule2.txt`): 600 furnished homes, 40000 to 40599, 10 minutes each, flown 24 December 2026 with one-way flaps that drag. This air is one straight wind that blows through walls. The new air that goes around walls comes next, and then this table flies again.

| | New rooms, middle body | New rooms, drawn bodies in moving air | Hard hits in 1,200 trips, middle body | Hard hits in 1,200 trips, drawn bodies |
|---|---|---|---|---|
| Never moves | 0.19 | 0.15 | 0 | 2 |
| Random, front only | 0.23 | 0.28 | 0 | 308 |
| Always forward, front only | 0.35 | 0.39 | 40 | 1,196 |
| t1, front only | 0.25 | 0.26 | 4 | 372 |
| Random, both sensors | 0.24 | 0.24 | 6 | 292 |
| Always forward, both sensors | 0.23 | 0.34 | 12 | 840 |
| t1, both sensors | 0.20 | 0.21 | 0 | 160 |

Nobody gets near 20 hits on drawn bodies. The air alone doesn't do it: a Belfy who never moved hit hard once in 600 trips. It's flapping while the wind pushes her too. Random hits hard about 1 time a trip in 8 to 10 cm/s air, and 1 time in 15 trips under 6 cm/s. The air range is a guess, and it's still being checked. It's in one place, at the top of `fast.py`.

Every room number is good to about 0.05. So t1 finds no more rooms than random, and always forward with only her nose is the one to beat.

Wind helps random and hurts always forward. Another helper flew 400 homes both ways, 10 minutes each:

| New rooms a trip | Still air | Straight wind, 5 cm/s |
|---|---|---|
| Random | 0.10 | 0.29 |
| Always forward | 0.54 | 0.35 |
| Always forward minus random | 0.44 +-0.08 | 0.07 +-0.07, so not proven |

So wind hides skill, and that's why still air decides. In the table above, a Belfy who never moves drifts into 0.19 rooms a trip. She stays in every table with moving air, and a room score there only means something next to hers.

How many trips? For rare things like new rooms, the spread of a gap squared is about the two averages added up. That fits: 0.69 to 0.76 worked out, 0.50 to 0.71 counted.

- To see twice as many rooms as random's 0.228, 4 times in 5: (1.96 + 0.84)^2 x (0.228 + 0.456) / 0.228^2 = 103 trips.
- 1,200 trips see a gap of 0.06 rooms, so a brain about 25% better than random.

## 4a. The truer nose

Written 24 December 2026, about 18:00, before any race brain flew. Everything above stays as it was. This part says what changes and why.

**Why.** The old nose heard the nearest thing in its view. The real chip averages all the light that comes back, so it misses thin and dark things, and sun shortens its reach. A brain picked with the old nose is the best one for a nose Belfy doesn't have.

**What changes.**

- **Every round flies the truer nose**, from `sim_to_real/sensor.py`. Each home gets its own chip, light and paint, picked from the ranges there by their own fixed dice. Every player meets the same ones, in every round. Most of those ranges are guesses, and nobody has measured John's sensor or rooms.
- **`all mixed` is a sunny room now.** It was the only round with weak sun, and it cut her sight at 0.76 to 3 m. In the truer nose, sun is the light in the room. In `all mixed` that light goes from 13.6 to 50, the sunniest third of the draws in the other rounds. An office is 5. In the middle one of 4,000 sunny rooms she hears a wall straight ahead up to 1.8 m away. With the old cut it was 1.9 m (worked out).
- **`lost readings` is gone.** The old nose lost readings at random. The real chip loses one when too little light comes back or the sun is too strong, and the truer nose does that by itself. With it on, this round was `as she is` a second time.
- **How wide she sees isn't drawn any more** in `wrong body` and `all mixed`. The maker's sheet says 27 degrees corner to corner. How dim the corners are is drawn in every round. Her sensor always sits level, like in door school. If John mounts it turned, this has to fly again.
- **No peeking is checked now.** In race homes, a player that opens a file its fingerprint doesn't hold gets no table, like in the sealed homes. So a brain has to load everything before its first look.
- **Random gets its own dice in every home.** It picks its moves from what she hears. With the truer nose she can hear nothing for a while, and then random made the same moves in two homes. In 24 of 100 homes that lasted more than 30 s. With the old nose it was 2 (measured, still air, 10 minutes). Now its dice start from the home's paint.
- **She can't freeze in a notch any more.** If she couldn't be pushed clear, she lost her turn too and stayed stuck for good. Now she keeps her turn. This came with the truer nose and changes every round.

**What that can change.**

- **Who wins can change.** `still air` decides, and it flies the truer nose now.
- **The pass limits stay, but they can be easier or harder to meet.** It's still 20 hard hits in 1,200 trips, but she hears less far. t1 is still one to beat, but it learned with the old nose. In `wrong body` the width of her view no longer changes from home to home, and that round has a safety line.
- **`all mixed` and `lost readings` can't change who wins.** Nobody could fail on them.

**Same budget, in moves.** Decided 24 December 2026, before any race run exists.

- **Every run gets the same 10 million moves and the same 5 pickings.** Minutes don't decide any more. This replaces the "Same budget" line of rule 1 in part 4b, "10 million moves or 60 minutes a run, whichever ends first". It holds for rule 2 too, which has no budget line of its own.
- **Why.** The old line gave a brain on a slow PC less practice. On a PC 4 times slower, a run got 3.84 million moves, not 9.92 (worked out with a pretend clock). Door school already counts moves.
- **What counts as a move.** Practice and a search's test flights, like before. The 5 pickings don't, because every run gets the same 5.
- **A time limit only stops a stuck run: 6 hours.** A run it stops doesn't count, and it's flown again from the start. How I picked it: a run takes about 30 to 36 minutes at normal speed, and the truer nose adds about 2 (worked out from timed lessons, pickings and looks). Ten times that is about 6 hours. A PC 4 times slower needs about 2 and a half hours, so an honest run never gets near it.
- **Other lines that lean on time.** In the "Stop rule" of part 4b, "no extra time" now means no extra moves, and a stuck run may start again too, not only a crashed one. "About one night" for 40 runs still fits: 4 at once take about 6 and a half hours at normal speed (worked out). In part 4, "Picking each run's best save" didn't say how many saves. It's 5. The minutes in the table of part 3 are guesses of how long a run takes, not limits.
- **`trainer.py` does this now.** It practises and picks with the truer nose too. A lesson is 400,000 moves, so 25 lessons make exactly 10 million, with a picking after every 5. It used to be 31 lessons of 320,000, which is 9.92 million. A brain whose run had other rules, moves or pickings can't enter a race home, and a brain that learned with the old nose never flies.

**Don't mix old and new.** Every score above this part was flown with the old nose. Today's players have to fly again with the new one before anyone compares. Race brains have to practise with the truer nose too. The air is still the old straight wind.

## 4b. Race rule 1 (replaced before any training)


- **Same budget.** 10 million moves or 60 minutes a run, whichever ends first. Test flights in a search count too. 5 runs a method, front only and then both sensors: 40 runs, at most 4 at once, about one night (guess).
- **Same homes, empty and furnished.** Practise on 10000 to 10199. Pick each run's best save on 60000 to 60399: fewest hits, then most floor. Judge on the first 1,200 that build from 50000 up.
- **Same pay.** New floor in m2, minus 10 for each hard hit.
- **No peeking.** Every brain's fingerprint is pushed before a judging home is opened. Someone who trained nothing keeps score. Floating still, random, always forward, t1 and the untuned pilot fly too.
- **Pass line**, for each sensor set and both kinds of home:
  1. At most 6 hard hits in 1,200 trips.
  2. The same with her body drawn from our guess ranges.
  3. With gaps 3, 4 and 6 on, air up to 0.10 m/s and flaps up to 20% uneven: at most 6 more hits than floating still.
  4. More floor than t1, with the whole 95% range of the gap above zero, and at least 8.0 and 4.7 m2, about what always forward sees. Until 23 December 2026 this said 9.1 and 5.1 m2, from the old body. It's the same test on the same homes. The numbers went down because the new body is slower, not because the rule got softer (table below).
- **Winner.** Of the methods with a brain that passes, the one whose 5 brains see the most floor on average.
- **Stop rule.** No extra time and no tuning once judging starts. Only a crash gets a restart. If nobody passes, nobody wins, and the next race needs new judging homes. If only line 2 fails, wait for her real push and score again.
- **Sealed homes 2000 to 2199.** Push the PREREG line, then fly each sensor set's winner, all in one run. To pass: zero hard hits, and more floor than the repo's old brain (`real_body_brain.json`), which flies in the same sealed run: same homes, same body with `like_chip` on, same sensors. The whole 95% range of the gap, home by home, must be above zero, in empty and in furnished homes. 6.43 and 3.83 m2 with the front sensor only, 7.59 and 4.30 with both: old body, no longer the bar. I changed this on 23 December 2026, before any race training, and nobody opened a sealed home to make the rule.

Old and new pass line, floor in m2, empty then furnished. Same homes, 40000 to 40599 (`saved/passline.txt`):

| | Old body | Wrong cone, 27 degrees side to side | Right cone |
|---|---|---|---|
| Always forward, both sensors (the pass line) | 9.13, 5.14 | 7.98, 4.71 | 8.01, 4.67 |
| Always forward, front only | 9.44, 5.53 | 8.26, 4.94 | 8.25, 4.91 |
| t1, both sensors | 8.15, 4.74 | 6.25, 3.70 | 6.27, 3.75 |
| t1, front only | 7.11, 4.52 | 6.38, 4.00 | 6.37, 4.00 |

It went down because of her push. At 0.6 power she gets 36% of her full push now, not 60%. That's a guess, nobody has measured it. With the old push back, always forward sees 9.25 and 5.06 m2. Moves that land late and the wider view change it by less than 0.1. None of these flights had flaps that drag, so today's body sees less.

The sums (`sums.txt`):

- Floor. The gap between two brains varies by up to 2.76 m2 from home to home. Seeing a 0.3 m2 gap 4 times in 5, with four methods, takes ((2.50 + 0.84) x 2.76 / 0.3)^2, about 950 homes. We fly 1,200.
- Hits. 6 in 1,200 means under 1 in 100 trips, 95% sure. Telling 0.02 from 0.005 a trip takes 873 trips each. Telling 0.01 from 0.005 takes 4,710, so that's a tie.
- Luck. With 5 runs each, we see a gap of twice the run-to-run spread 79% of the time. With 3, 46%.

## 5. The first three steps

1. **Done: the fast simulator is fixed.** It matches the normal one at every step on 100 fresh trips.
2. **Done: the scoreboard is built** (`judge.py`). Two things to add before the race: a round with all the faults mixed, and a tighter lock on the sealed homes, because today any old line from `PREREG.md` opens them. Then add t1 and fly it.
3. **Test bet 1 before building it.** Write `sim/runs/brain_race/ceiling.py`: tell the pilot her true speed and hidden walls, front only, same homes. If hits don't fall by half, drop bet 1. With both sensors, over four settings, true speed took them from 0.328 to 0.262, and a right eye too took them to 0.148 (`saved/ceil.txt`).

Then add gaps 3, 4 and 6 to the fast simulator, push the PREREG line and start.

## For John to decide

1. Your sealed bar is zero hard hits. A brain that hits once in 200 trips would fail it 86% of the time. I'd allow 3 in the 400 sealed trips. It stays zero unless you say so.
2. I left the optional turn sensor out of the full parts list. Her code can't read it yet.
3. When her first real flap is on, let her float, say "back" and see if she goes back. If she goes ahead, the film folds one way, and backing off can't save her from a wall. A stiffer flap fixes that.
4. Do you want her flaps to stop 0.9 m from a wall, not back her off at 0.45 m? Always forward in 400 furnished homes hit hard 11 times in 100 trips, not 22, with flaps that fold halfway, and 22 times, not 113, with flaps that fold flat. But she saw 13 to 30% less floor, and her real board's program would have to change. With stiff flaps it's 5 times, not 7, so she hardly needs it.
