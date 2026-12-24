# Door school: the rule, written before the scored flights

23 December 2026. All of this is the simulator. She has never flown.

**The question.** Can any brain learn to find a door and go through it on purpose, better than random?

## What everybody flies

- **Body.** The chip-like body from commit 3ac3a73. I pick how fast she ends up flying straight ahead in still air. Slower means weaker flaps, so she also turns slower. The other numbers are the middle guesses in `body.json`, with 0.05 m/s of room air.
- **Homes.** Levels 7, 8 and 9: a room and a hallway, plus 1 or 2 more rooms. Practice on 46500 to 47999, scores on 48000 to 49999. No brain ever practises in a score home.
- **A new room** counts when her whole body is in it. Each room counts once. The room she starts in doesn't count.
- **Whole house trips** last 10 minutes and start anywhere, facing any way. **At a door trips** last 5 minutes and start close to a doorway, facing it, give or take 29 degrees.
- **Same start for everybody.** In one home every player gets the same start, body and air.
- **Ranges** are 95%. The 3 homes built from one seed share rooms, so they count as one.

## Step 2: the brain that knows everything

- It knows her speed, her spin, the air, the walls, the way to the nearest new room, and where the doorway is. No real Belfy can know this. It only shows what's possible.
- It practises on 300 seeds (46500 to 46799), all 3 levels, doors 0.71, 0.80 and 0.90 m, and speeds from 3 to 14 cm/s. 20 minutes a run, 3 runs (seeds 0, 1 and 2). The lessons are the list called LESSONS in `school.py`.
- Scores on homes 48000 to 48199 at 3.5, 6, 8 and 14 cm/s, with 0.71, 0.80 and 0.90 m doors: 600 trips for each mix.
- Against it: random moves, a new one every 0.3 s like everybody else's random, random moves held for 1.2 s like my brains, and just floating.
- **It can learn doors** at a speed and door width if, on whole house trips, the whole range of its gap over both kinds of random is above zero, for the average of the 3 runs and for each run alone.
- **Almost never** means under 10% of at a door trips get through. **Mostly** means over 50%.
- If it can't learn doors at any speed with 0.90 m doors, I stop.

**Fly step 2 again** with the saved brains, from `sim/runs/door_school`. The numbers should come out exactly the same:

    python school.py score mine.csv random "random held" still saved/told_0.json saved/told_1.json saved/told_2.json --speeds 0.035 0.06 0.08 0.14 --doors 0.9 0.8 0.71
    python school.py table mine.csv

The saved flights are in `scores/told.csv`. `scores/told_runs_0_1.csv` is the first look, before the 3rd run was done.

**Speed against air**, for the flap design. No new practice, and no bar, it's only a map. Whole house trips with 0.90 m doors on homes 48000 to 48099: 300 trips for each run, speed and air. The brains practised with 0 to 5 cm/s of air and speeds of 3 cm/s and up, so 10 cm/s of air and 2 cm/s of speed are new to them.

    python school.py score mine.csv saved/told_0.json saved/told_1.json saved/told_2.json --trips "whole house" --speeds 0.02 0.03 0.04 0.05 0.06 0.08 0.1 0.12 0.14 --air 0 0.025 0.05 0.1 --homes 48000-48099
    python school.py half mine.csv

## Step 3: her real senses

Rewritten after step 2's practice and before any step 3 brain was scored. New since the first version: the copying start, the wall pilot as a second bar, longer runs and more homes.

- The nose sensor alone first. Same net, same lessons, same doors and speeds as step 2. It gets the same 40 numbers her brain gets today and its own memory.
- **Two ways to start.** From nothing, or by copying the hand made wall pilot from `sim_to_real/cross_house.py` and letting go of it over the first 30% of the run.
- 40 minutes a run on 600 seeds (46500 to 47099), 3 runs each (seeds 0, 1 and 2). Then 3 runs of the better way with the second sensor, 28 degrees to her left.
- Scores on homes 48200 to 48599, which step 2 never used: 1,200 trips for each mix. Speeds drawn from 3 to 14 cm/s, and at 3.5, 6 and 8 cm/s.
- **The bar.** On whole house trips with 0.90 m doors and drawn speeds, the whole range of its gap over both kinds of random is above zero, for the average of the 3 runs and for each run alone.
- **The higher bar.** The same, over the wall pilot on her nose sensor. In my flock that pilot thinks at every look but moves once every 1.2 s, like my brains do.
- If I change the setup after I see a score, it needs new score homes.
