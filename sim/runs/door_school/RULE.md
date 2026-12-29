# Door school: the rule, written before the scored flights

23 December 2026. All of this is the simulator. She has never flown.

**The question.** Can any brain learn to find a door and go through it on purpose, better than random?

## What everybody flies

- **Body in step 2.** The chip-like body from commit 3ac3a73. I pick how fast she ends up flying straight ahead in still air. Slower means weaker flaps, so she also turns slower. The other numbers are the middle guesses in `body.json`, with 0.05 m/s of room air.
- **Homes.** Levels 7, 8 and 9: a room and a hallway, plus 1 or 2 more rooms. Practice on 46500 to 47999, scores on 48000 to 49999. No brain ever practises in a score home.
- **A new room** counts when her whole body is in it. Each room counts once. The room she starts in doesn't count.
- **Whole house trips** last 10 minutes and start anywhere, facing any way. **At a door trips** last 5 minutes and start close to a doorway, facing it, give or take 29 degrees.
- **Same start for everybody.** In one home every player gets the same start, body and air.
- **The air turns.** The simulator's air blows one way all trip, even through walls. A checker found that slow trips were mostly a ride downwind. So from 24 December the air also turns all the way around once in 1 to 5 minutes, one way or the other. That's a guess: I looked for a source and found none. Step 2 below flew in one steady wind.
- **Downwind and upwind** say how the air blew at the start: toward the next room, or away from it. Every table shows both.
- **Same number of tries.** Every brain practises the same number of moves, not minutes, so a busy PC can't make one worse.
- **Ranges** are 95%. The 3 homes built from one seed share rooms, so they count as one.

## Step 2: the brain that knows everything, in one steady wind

- It knows her speed, her spin, the air, the walls, the way to the nearest new room, and where the doorway is. No real Belfy can know this. It only shows what's possible.
- It practises on 300 seeds (46500 to 46799), all 3 levels, doors 0.71, 0.80 and 0.90 m, and speeds from 3 to 14 cm/s. 20 minutes a run, 3 runs (seeds 0, 1 and 2). The lessons are the list called LESSONS in `school.py`.
- Scores on homes 48000 to 48199 at 3.5, 6, 8 and 14 cm/s, with 0.71, 0.80 and 0.90 m doors: 600 trips for each mix.
- Against it: random moves, a new one every 0.3 s like everybody else's random, random moves held for 1.2 s like my brains, and just floating.
- **It can learn doors** at a speed and door width if, on whole house trips, the whole range of its gap over both kinds of random is above zero, for the average of the 3 runs and for each run alone.
- **Almost never** means under 10% of at a door trips get through. **Mostly** means over 50%.
- If it can't learn doors at any speed with 0.90 m doors, I stop.

**What came out**, whole house trips with 0.90 m doors, share that reached a new room. One steady wind of 5 cm/s, 600 trips each:

| top speed | the 3 brains, and each alone | started downwind | started upwind | random |
|---|---|---|---|---|
| 3.5 cm/s | 22% (24, 20, 21) | 58, 50, 51% | 2, 2, 2% | 12% |
| 6 cm/s | 78% (96, 68, 70) | 96% (brain 2 only) | 38% (brain 2 only) | 13% |
| 8 cm/s | 99% (100, 98, 99) | 100, 100, 100% | 99, 97, 98% | 14% |

The 3 brains at 6 cm/s are far apart. They practised the same minutes but not the same tries: 32, 22 and 26 million. That may be why, nobody tested it.

**Fly step 2 again** with the saved brains, from `sim/runs/door_school`. Go to commit 79da2ae first, because the air and the tables changed after it. The numbers should come out exactly the same:

    python school.py score mine.csv random "random held" still saved/told_0.json saved/told_1.json saved/told_2.json --speeds 0.035 0.06 0.08 0.14 --doors 0.9 0.8 0.71
    python school.py table mine.csv

The saved flights are in `scores/told.csv`. `scores/told_runs_0_1.csv` is the first look, before the 3rd run was done.

**Speed against one steady wind**, for the flap design (`scores/air.csv`). No new practice, and no bar, it's only a map. Whole house trips with 0.90 m doors on homes 48000 to 48099: 300 trips for each run, speed and air. The brains practised with 0 to 5 cm/s of air and speeds of 3 cm/s and up, so 10 cm/s of air and 2 cm/s of speed are new to them.

    python school.py score mine.csv saved/told_0.json saved/told_1.json saved/told_2.json --trips "whole house" --speeds 0.02 0.03 0.04 0.05 0.06 0.08 0.1 0.12 0.14 --air 0 0.025 0.05 0.1 --homes 48000-48099
    python school.py half mine.csv

## Speed against turning air, for the flap design

Written before it was flown. The same 3 saved brains and no new practice, so it's still only a map. They practised in steady wind.

- Fresh homes 48700 to 48799, 0.90 m doors, whole house trips: 300 trips for each brain, speed and air. Random flies the same trips.
- The number John needs: how fast she must be to reach a new room in half of the trips, for each air speed.

    python school.py score scores/turning.csv random saved/told_0.json saved/told_1.json saved/told_2.json --trips "whole house" --speeds 0.02 0.03 0.04 0.05 0.06 0.08 0.1 0.12 0.14 --air 0 0.025 0.05 0.1 --homes 48700-48799
    python school.py half scores/turning.csv

**What came out.** The speed where half of the trips reach a new room, for the average of the 3 brains and each alone. How the air turns is a guess.

| the room's air | steady wind | turning air |
|---|---|---|
| 0 cm/s | 2.2 (under 2, 2.2, 2.3) | 2.3 (2.1, 2.3, 2.4) |
| 2.5 cm/s | 3.0 (2.7, 3.2, 3.2) | 2.5 (2.4, 2.6, 2.7) |
| 5 cm/s | 5.0 (4.6, 5.4, 5.3) | 3.7 (3.5, 3.8, 3.8) |
| 10 cm/s | 9.4 (8.8, 10.0, 9.9) | 6.2 (6.0, 6.3, 6.4) |

Air that turns is easier than one steady wind. My guess is that she waits for it to come around, nobody checked. Trips that started upwind now do as well as downwind ones. The two columns flew in different homes. These brains know everything, so I expect a real Belfy to need more speed than this. 10 cm/s of air was new to them.

## Step 3: her real senses, in still air

Written again on 24 December, before any step 3 brain was scored. New: the paddle body, still air, always forward as a rival, and tries instead of minutes.

- **Body.** The one from john/race-ground at 04bb912: her flaps row like paddles, so the push fades as she speeds up. It hasn't passed its review yet. If it changes, all of this gets flown again. I worked out 3.9 cm/s for the middle body at her chip's 60% power and 6.5 at full power.
- **Still air.** Nothing can carry her, so every new room is her own work. Never moving must score exactly 0. I check that first.
- **What she knows.** Only her nose sensor: the 40 numbers her brain gets today, and its own memory.
- **Two ways to start**, always shown apart. **From nothing**, or **copied**: it copies the hand made wall pilot from `sim_to_real/cross_house.py` and lets go of it over the first 30% of the tries.
- **Did the copying work?** Another helper's copying looked fine and did nothing. So every brain is also saved after 30% of its tries, when a copied one has just let go. On practice homes 47100 to 47199, which no brain practised in, I count how often it makes the pilot's move. If the copied one isn't at least 10 points above the one from nothing, I stop, fix the copying and start again.
- **A fairer price for a hard hit.** It used to cost 0.05, the same as 25 cm of progress, so one new room paid for 20 hits. The race allows about 20 hits in 1,200 trips. From the first run from nothing on, a hard hit costs 1, as much as a new room pays. The one copied run was already going, so it paid 0.05.
- **Only one copied run for now.** Always forward beats the wall pilot in still air, so copying it teaches the wrong thing. The other copied runs wait until john/cross-a-house has a pilot that beats always forward in still air. I stopped the one copied run after its early save. It made the pilot's move 51 to 52% of the time in homes it hadn't seen, against 20% for random, and found no more rooms than random: 0.05 and 0.07 a trip against 0.06 and 0.09 (300 trips each, 60% and full power).
- **Every counted run learns on the graphics card** (RTX 5080), so nobody compares a card run with a core run. The flying stays on one core. I timed 3 rounds of 65,536 tries each, on a busy PC with 1 core:

| | whole round | flying | learning | tries a second |
|---|---|---|---|---|
| card, old code | 2.4, 2.5, 2.6 s | 1.1, 1.1, 1.2 s | 1.1, 1.2, 1.2 s | 25,000 to 28,000 |
| card, a whole piece at once | 2.2, 2.4, 1.5 s | 1.4, 1.6, 1.0 s | 0.6, 0.4, 0.3 s | 28,000 to 45,000 |
| cores, a whole piece at once | 4.3, 4.4, 4.3 s | 0.8, 0.8, 0.8 s | 3.0, 3.0, 3.0 s | 15,000 |

- **Order.** 5 runs with guessing and 5 without (seeds 0 to 4), all from nothing. They go in pairs, one of each kind at the same time, so a stop halfway still leaves fair pairs.
- **Practice.** 30 million tries a run, homes 46500 to 47099, doors 0.71, 0.80 and 0.90 m. Half of the trips fly the middle body and half a drawn one, at 60% power up to all of it.
- **Scores.** Homes 48200 to 48599, 1,200 trips for each mix, 0.90 m doors, the middle body at 60% power and at full power. Whole house trips decide. At a door trips are only shown.
- **On the same trips:** never moves, random, random held for 1.2 s, always forward, and the wall pilot with her nose sensor. In my flock that pilot thinks at every look but moves once every 1.2 s, like my brains do.
- **The bar**, for each power: on whole house trips, the whole range of its gap over both kinds of random and over always forward is above zero, for the average of the runs and for each run alone. Each brain also needs at most 20 hard hits in 1,200 trips at that power, the race's own line for the middle body. Few runs can only prove a big win, so a small gap is called "not proven".
- **The higher bar.** The same, over the wall pilot too.
- Then the brain that knows everything practises on this body in the same way, to show what's possible. After that, the better way to start gets the second sensor, 28 degrees to her left.
- If I change the setup after I see a score, it needs new score homes.

The commands are at the end of this file.

### A small try: make her memory guess where things are

Written before it was flown. The weak number is new rooms with only her nose. On practice homes 47100 to 47199, always forward got 0.39 rooms a trip at 60% power and 0.60 at full power, and the wall pilot got 0.23 and 0.34. So always forward is the one to beat.

- **The idea.** In practice only, her memory also has to guess everything the told brain knows: how fast she's going, the way to the next room, the next doorway and the walls around her. The guesses never fly. In [this paper](https://arxiv.org/abs/2107.06011) a brain with no map went from 16.7% to 43.0% success when its memory had to guess where its target was and if it had seen it.
- **The try.** One run from nothing with guessing (`--guess 0.25`, seed 0, 30 million tries) beside the same run without it. Whole house trips on practice homes 47200 to 47399, which no brain practised in, with never moves and always forward beside them.
- **Keep it** if the whole range of its gap over the run without guessing is above zero at 60% power or at full power, and it isn't below zero at the other. It passed, but both runs practised with the pay bug below. So both kinds get 5 fresh runs, and "Which kind wins" below decides between them.

### Two free looks at finished brains

- **Does she use her memory for long?** I wipe a finished brain's memory every 64 moves (77 s, one piece of practice) and fly the same trips again, on practice homes 47200 to 47399. If her new rooms don't drop, she isn't using long memory. Then longer pieces of practice are the next thing to try.
- **What does her memory know?** `school.py knows` checks each of the 48 things on its own against always guessing the average, on practice homes 47400 to 47499. It fits straight line guesses to her memory in half of those homes and tests them in the other half, so it works on brains that never practised guessing too.

### What the look says (24 December)

This is **1 run from nothing without guessing, and 1 with it**, on the practice homes 47200 to 47399, 600 trips a row, still air, middle body, 0.90 m doors, all in the simulator. The score homes 48200 to 48599 are still unused.

| new rooms a trip | 60% power | hard hits | full power | hard hits |
|---|---|---|---|---|
| never moves | 0.00 | 0 | 0.00 | 0 |
| random | 0.03 +-0.01 | 0 | 0.07 +-0.02 | 0 |
| random held | 0.03 +-0.02 | 0 | 0.09 +-0.02 | 0 |
| wall pilot | 0.23 +-0.04 | 0 | 0.33 +-0.05 | 0 |
| always forward | 0.40 +-0.05 | 0 | 0.57 +-0.06 | 26 |
| from nothing, run 0 | 0.41 +-0.05 | 0 | 0.59 +-0.06 | 26 |
| the same brain, memory wiped every 77 s | 0.39 +-0.06 | 0 | 0.59 +-0.07 | 27 |
| from nothing with guessing, run 0 | 0.53 +-0.06 | 0 | 0.76 +-0.07 | 34 |
| the same brain, memory wiped every 77 s | 0.49 +-0.06 | 0 | 0.69 +-0.07 | 21 |

| gap in new rooms a trip | 60% power | full power |
|---|---|---|
| run without guessing, over always forward | +0.02 +-0.06 | +0.01 +-0.07 |
| run with guessing, over always forward | +0.14 +-0.08 | +0.19 +-0.09 |
| run with guessing, over the run without | +0.12 +-0.08 | +0.18 +-0.09 |

How often each brain picks each move. Always forward only picks forward, so that column is also how often she does the same as always forward:

| brain | power | nothing | forward | back | left | right |
|---|---|---|---|---|---|---|
| without guessing | 60% | 0.1% | 91.0% | 0.0% | 0.0% | 8.9% |
| without guessing | full | 0.2% | 80.8% | 0.0% | 0.0% | 19.0% |
| with guessing | 60% | 0.7% | 66.4% | 0.5% | 31.4% | 1.0% |
| with guessing | full | 3.4% | 59.7% | 3.3% | 29.0% | 4.6% |

- **The run without guessing is mostly always forward.** It beats random and the wall pilot, but not always forward.
- **The run with guessing beats always forward at both powers**, and it passes the "keep it" rule above. It isn't proven yet that guessing is the reason. It's 1 run against 1, and runs differ a lot by luck. It also had 34 hard hits against 26.
- **Memory over minutes isn't proven for either brain.** Wiping it changed the rooms by -0.02 +-0.04 and 0.00 +-0.06 without guessing, and by -0.04 +-0.07 and -0.07 +-0.08 with it.
- **Copying did copy.** After 30% of the tries the copied brain made the pilot's move 51 to 52% of the time, and the one from nothing 4 to 7% (300 trips each, homes 47100 to 47199). But the copied one found 0.05 and 0.07 rooms a trip, and the one from nothing 0.35 and 0.54. They also paid a different price for a hard hit, 0.05 and 1.

### A bug in the practice pay, found on 24 December

The map of the way to each room is made of 5 cm squares. It shut some squares at door corners where she does fit, so one small move there paid -12.8 and the next one +12.8. A new room pays 1. In homes 46500 to 46519, always forward got such a payout in 65 of 600 trips. With the fix it's 0 of 600.

- **Both runs above practised with this bug.** Their scores count rooms, so the table stands. The runs in the morning start over with the fix, and none of these two goes into the final table.
- **The old map also opened doors 1 cm too narrow for her.** Now a square is open only if her body fits somewhere in it. The map looks at smaller and smaller squares, down to 3 mm.
- The fix moves 1 of the 600 starts in homes 47200 to 47399. For exactly the same look, use commit a2b4c9d.

### A bug in the narrow doors, found on 24 December

When I made a doorway narrower, one of its two posts was a line with no thickness. So half of the posts were too thin, and she had more room on one side of a 71 cm or 80 cm door than on the other. That's fixed. Scores with 90 cm doors stand, because the homes are built with 90 cm doors, so nothing was narrowed. The step 2 scores with 71 cm and 80 cm doors were flown with thin posts, so don't use them until they're flown again. Every brain saved before this fix practised with thin posts.

### A bug in her first look, found on 24 December

Her nose sensor stops at 3 m, but the first look of a trip could say 3 to 4 m. Another helper counted that in 128 of 5,000 starts in homes 46500 to 46529. Now the simulator takes the first look with the same rules as every later one, for both sensors.

Every brain saved before this fix practised with it, the 2 old nose brains too, and their scores were flown with it.

### A truer nose, before any of the 10 fresh runs

Written on 24 December, before any of the 10 fresh runs started. The practice nose gave the nearest thing in its view. The real chip averages all the light that comes back, so it misses thin and dark things. Another helper took 1,000 looks in office light in each kind of home and counted when the practice nose hears something and the truer one hears nothing: 163 in furnished homes, 199 in plain ones. In dim rooms it was 126 to 134, in sunny ones 408 to 480. That's worked out in the simulator. Nobody has measured John's own sensor.

- **The nose.** All 10 brains practise and are scored with the truer nose, from `sim_to_real/sensor.py`. Everybody else in the table flies with the same nose.
- **Light, paint and chip.** Every practice trip draws a new chip, a new light and new paint from the ranges in `sensor.py`, because nobody has measured John's rooms. Most of those ranges are guesses.
- **On the score homes** they're drawn too, from their own fixed dice, so every player gets the same ones on the same trip. The winner is decided on that mix.
- **Dim, office and sunny.** The table also shows the new rooms for each kind of light. It's only shown and never picks a winner. The light goes from 1 to 50 (office is 5). Dim is under 3.7, office is 3.7 to 13.6 and sunny is above that, so each kind gets about a third of the trips. Those two lines are my pick.
- **No sun twice.** The old "sun" trouble, which made her reach shorter, stays off.
- **How far she hears.** The new nose hears a wall straight ahead up to 2.8 m away in dim light, 2.5 m in office light and 1.4 m in sunny light (worked out, with ST's typical chip and light paint). The old one heard it up to 3 m.
- **The notch fix.** She used to get stuck in a gap too small for her: if she couldn't be pushed clear, her turn was taken back too. Now she keeps her turn, so she can turn her nose out. All 10 brains and everybody else in the table fly with that.
- **Still air stays.** Nothing about who wins changes.
- **Older numbers in this file** were flown with the old nose, so don't compare them with the new table.
- **The wall pilot** keeps the settings it was tuned with on the old nose.

### Which kind wins, with guessing or without

Written before any of the 10 fresh runs started. `night.py score` prints this for each power, from 5 brains of each kind on the score homes 48200 to 48599, whole house trips, 1,200 trips a brain.

1. **Hard hits come first.** A kind whose 5 brains average more than 20 hard hits in 1,200 trips can't win at that power. If only one kind stays under that, it wins there. If both go over it, nobody does. Brain 2 above hit 34 times in 600 trips at full power, about 68 in 1,200, so it would be out there.
2. **Then new rooms.** The gap between the two kinds gets two 95% ranges. Home by home asks if these 10 brains really differ. Run by run asks if this way of practising is better, and it uses only the 5 averages of each kind. A kind wins only if both whole ranges are on its side of zero. If not, it's "not proven".
3. **60% power decides**, because that's how hard her chip flaps today. If nobody wins there, full power decides in the same way. If nobody wins there either, I keep the kind without guessing, because it's simpler, and I say that guessing isn't proven.
4. **The one brain for the race** comes from the winning kind, but it's picked on other homes, 47700 to 47899, so luck on the score homes can't pick it. Of its brains with at most 10 hard hits in 600 trips at 60% power, it's the one with the most new rooms. If none has 10 or fewer, it's the one with the fewest hits. Its score that counts is the one on 48200 to 48599.

If fewer than 5 pairs finish, nothing is scored until the rest are done, because homes are only new once.

### The 10 runs and their score

From `sim/runs/door_school`:

    PY=C:/Users/john4/Claude/Projects/HeyBelfy/sim/.venv/Scripts/python.exe
    $PY night.py practise
    $PY night.py score

- `practise` runs 2 at a time at idle priority. It skips a brain that's already saved, so the same command goes on after a stop. First it checks that every saved brain is exactly what its run should have made: the seed, guessing or not, homes, tries, moves practised, and a log that says finished. If one is off, or another program is still practising one, nothing starts. It doesn't start a run if the code, her body, her nose or their settings changed since the first one began, or if there's code that was never committed.
- `score` does the same check on all 10, and stops before it opens a score home if a brain, the code, her body, her nose or a setting changed. So don't change any code until the scores are in.
- Every practice run and every scoring builds its own machine code from nothing, because an old saved copy can keep old numbers.
- Every run has its own log in `saved/logs`. The last line says "finished", or "DIED" with the exit code and the time.
- The two brains with the pay bug are in `saved/with_the_bug`. They have no fingerprint, so they only fly at commit 0e5675d.
- A saved brain that's cut short, has a broken number, has a layer of the wrong size or was changed after it was saved won't load. It stops with a sentence that says why.

## The 10 brains, 24 December 2026

All of this is the simulator. She has never flown.

**What flew.** 5 brains that practised with guessing and 5 without, from nothing, 30,015,488 moves each, all with the code at commit 05baee8. Scored on homes 48200 to 48599: whole house trips of 10 minutes, still air, the middle body, 0.90 m doors, 1,200 trips a row. The brains know only what her nose sensor tells them. The ranges are 95%.

At 60% power, how hard her chip flaps today:

| who flies | new rooms a trip | reached a new room | hard hits |
|---|---|---|---|
| never moves | 0.00 +-0.00 | 0% | 0 |
| random | 0.04 +-0.01 | 3% | 0 |
| random held | 0.03 +-0.01 | 3% | 0 |
| wall pilot | 0.23 +-0.03 | 18% | 0 |
| always forward | 0.42 +-0.04 | 32% | 0 |
| nose_0 | 0.73 +-0.05 | 45% | 0 |
| nose_1 | 0.68 +-0.05 | 43% | 0 |
| nose_2 | 0.65 +-0.05 | 42% | 0 |
| nose_3 | 0.80 +-0.05 | 50% | 0 |
| nose_4 | 0.67 +-0.05 | 44% | 0 |
| all 5 without guessing | 0.70 +-0.03 | 45% | 0 in 1,200 trips |
| nose_guess_0 | 0.81 +-0.05 | 49% | 0 |
| nose_guess_1 | 0.69 +-0.05 | 44% | 0 |
| nose_guess_2 | 0.63 +-0.05 | 38% | 0 |
| nose_guess_3 | 0.72 +-0.05 | 46% | 0 |
| nose_guess_4 | 0.76 +-0.05 | 49% | 0 |
| all 5 with guessing | 0.72 +-0.03 | 45% | 0 in 1,200 trips |

At full power:

| who flies | new rooms a trip | reached a new room | hard hits |
|---|---|---|---|
| never moves | 0.00 +-0.00 | 0% | 0 |
| random | 0.07 +-0.02 | 6% | 0 |
| random held | 0.09 +-0.02 | 8% | 0 |
| wall pilot | 0.37 +-0.04 | 26% | 2 |
| always forward | 0.68 +-0.05 | 47% | 71 |
| nose_0 | 1.09 +-0.05 | 64% | 125 |
| nose_1 | 1.03 +-0.04 | 62% | 60 |
| nose_2 | 1.02 +-0.05 | 62% | 96 |
| nose_3 | 1.09 +-0.04 | 66% | 104 |
| nose_4 | 1.03 +-0.05 | 63% | 63 |
| all 5 without guessing | 1.05 +-0.03 | 64% | 90 in 1,200 trips |
| nose_guess_0 | 1.14 +-0.05 | 69% | 98 |
| nose_guess_1 | 0.79 +-0.05 | 49% | 20 |
| nose_guess_2 | 0.82 +-0.05 | 48% | 82 |
| nose_guess_3 | 0.91 +-0.05 | 57% | 100 |
| nose_guess_4 | 1.17 +-0.04 | 72% | 95 |
| all 5 with guessing | 0.97 +-0.03 | 59% | 79 in 1,200 trips |

**What the rule says**, in the order it was written above:

- **At 60% power, guessing is "not proven".** With guessing they found +0.02 +-0.04 more rooms a trip home by home, and +0.02 +-0.09 run by run. Both ranges cross zero.
- **At full power it's "nobody, both hit too much".** That's 79 hard hits in 1,200 trips with guessing and 90 without. The line is 20. The gap in new rooms was -0.08 +-0.04 home by home and -0.08 +-0.19 run by run.
- **So the kind without guessing stays.** The rule's own words: "If nobody wins there either, I keep the kind without guessing, because it's simpler, and I say that guessing isn't proven."
- **The one brain is nose_3.** On the pick homes 47700 to 47899 it found the most new rooms of the 5 without guessing, 0.85 a trip with 0 hard hits in 600 trips at 60% power. Its score that counts is the one above, 0.80 +-0.05.
- **The bar passes at 60% power and not at full power.** At both powers all 10 brains beat both kinds of random and always forward, each on its own. But at full power 9 of the 10 hit hard more than 20 times, and the other one exactly 20. The higher bar, over the wall pilot too, comes out the same way.

**What the second helper found.** These numbers come from the helper's own logs, which aren't in this folder:

- **The scores repeat.** nose_3 and always forward flew all their score trips again, at both powers. Every trip came out the same. The other 9 brains weren't flown again, but the rooms, gaps and hits of all 10 were counted again from the saved trips.
- **No hole found.** The helper wrote a second copy of the brain and a second count of rooms and walls, and flew 600 trips on practice homes 47100 to 47299. She was never inside a wall, and she never moved more than 0.3 mm farther than her speed explains. The two room counts agreed in all 600 trips for nose_3 at both powers. For always forward at full power they agreed in 599 of 600.
- **She really uses her nose.** On those homes nose_3 found far fewer rooms without it. With her nose hidden it scored exactly like always forward. With the moves it picked on another trip it did even worse:

| new rooms a trip, nose_3 | 60% power | full power |
|---|---|---|
| as it is | 0.81 | 1.15 |
| with her nose hidden | 0.46 | 0.71 |
| with its moves from another trip | 0.27 | 0.33 |
| always forward, for comparison | 0.46 | 0.71 |

**Weak spots.** These count as much as the good news:

- **0 hard hits at 60% power proves nothing.** A hard hit needs 6 cm/s. On practice homes 47100 to 47499 the middle body never went faster than 4.9 cm/s at that power, whoever flew it: nose_3, always forward or the wall pilot. So 0 is what anybody would get.
- **Other bodies hit hard, also at 60% power.** Her real body isn't measured, so nose_3 also flew 1,200 trips in those homes with a drawn body each time. It hit hard 298 times, in 165 of the trips. Its lead over always forward went from +0.41 to +0.26 rooms a trip. Always forward hit 603 times there.
- **About half of the trips reach no new room.** At 60% power nose_3 got to one in 50% of its trips, and the 5 without guessing in 45%.
- **It's far from a whole home.** In the biggest homes there are 3 new rooms to find, and nose_3 found 1.02 a trip at 60% power.
- **The doors were 0.90 m wide.** Many real doors are narrower. The brains practised with 0.71 and 0.80 m doors too, but nobody scored them there.
- **The air stood still.** Nothing here says how she does in moving air.

**Too big to say**, from these flights:

- "Belfy can find doors." Only in the simulator.
- "She doesn't crash." See the first two weak spots.
- "Guessing helps", or "guessing doesn't help". Neither is proven.
- "nose_3 is the best brain." It won by the rule, from the 5 without guessing. nose_guess_0 scored 0.81 and nose_3 0.80, too close to call.
- "She explores the whole house." At 60% power, half of the trips never reach a second room.
- "It will work on the real Belfy." Nobody knows how her real body flies.

**Check it yourself.** The 10 brains are in `saved/paddles`, their logs in `saved/logs`, and `nose.csv` (the score homes), `look.csv` (the pick homes) and `ten_scores.log` in `scores`. A test in `test_door_school.py` checks that each brain is the one its log says it saved, and that the two csv files still give the tables in the log. It can't tell if a brain really flew its row. For that, fly one again, from `sim/runs/door_school`, at commit 60aed34. It has the brains, and she flies there with the same code as in 05baee8:

    git checkout 60aed34
    python school.py score mine.csv forward saved/paddles/nose_3.json --homes 48200-48599 --trips "whole house"

Each line in `mine.csv` should also be in `scores/nose.csv`, to the last digit.
