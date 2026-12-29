# What could teach Belfy to find new rooms, and what would fail in a real house

24 December 2026. Reading and sums only. I flew nothing, trained nothing and changed no code. Belfy has never flown.
**Measured** means the people on that page counted it. **Ours** means we counted it in our simulator. **Worked out** is my sum. **Guess** is a guess.
I read race-trainer 8eb0b85, race-ground 04bb912, door-school f004732 and real-homes 179b5ba.

## First: does a simple rule beat a trained brain?

**Today, yes.** I found nobody who tested a robot with one nose sensor on finding rooms, so this comes from robots that are close.

- Ours, in moving air: always forward finds 0.35 new rooms a trip, our best trained brain (t1) 0.25, never moving 0.19. In still air on the newest body, at 60% power, always forward gets 0.39 and the wall rule 0.23 (door school's `RULE.md`). No nose-only brain from door school has a score yet.
- Measured, real wheeled robot in an office, 2 routes ([paper](https://ar5iv.labs.arxiv.org/html/1909.10972)): the rule finished both, a brain trained from nothing finished neither. The rule with a learned correction finished both, in 211 and 223 s against the rule's 256 and 422 s.
- Measured, simulated houses ([paper](https://ar5iv.labs.arxiv.org/html/1903.01959)): "go straight, turn when you bump" beat a brain paid for curiosity. A brain with a camera, paid for new floor, beat the rule.
- The other side. Measured, real 4-sensor drone ([paper](https://ar5iv.labs.arxiv.org/html/1909.11236)): the brain found a lamp in 94% of flights, the rule in 75%. It could sense the lamp getting brighter. Belfy has nothing like that for a door.

## The 5 ideas, best first

### 1. Fix the wall rule, then let a brain only correct it

- **What.** The wall rule keeps track of her turns in its head, using the old body. That makes it a weak teacher and too low a bar.
- **Number.** The office robot above: rule plus correction 2 of 2, brain alone 0 of 2 (measured, one try a route).
- **What I found.** `MIDDLE` in `cross_house.py` still holds the old push. The rule thinks a half turn takes 22 s. On the new paddle body it takes 42 s, so when the rule thinks she turned 180 degrees, she turned about 82. It also thinks she tops out at 8.1 cm/s, not 3.9 (all worked out from the code, for 60% power). That may be why the wall rule beat random on the old body and loses to always forward on this one (guess).
- **Different for Belfy.** That robot had a wide laser scan, a map and a goal. She has one beam and no goal.
- **Test that could prove it wrong.** Give the rule the paddle push, tune it again on homes 43100 to 43159, then fly old rule, new rule, always forward, random and never moves in still air. Homes 47500 to 47899, 1,200 trips. If the new rule minus the old one has zero in its 95% range, the wrong body wasn't the problem. If it doesn't beat always forward, don't copy it.
- **Touches.** `sim_to_real/cross_house.py`, about 10 lines, and `knobs.json`. The correction comes later: about 30 lines in `school.py`.
- **Could replace.** The copy step in `school.py`, and the leash in `trainer.py`. A check showed that the leash's copying did nothing (58% against 57%).

### 2. In practice, make her memory guess what she can't feel

- **What.** While she trains, her memory must also guess her speed and where things are. The simulator knows the answers, and the guessing part never flies. **Door school built this tonight** (`--guess`), before I finished. So this is what I'd add, not a new idea.
- **Number.** Measured, a simulated robot with a camera and no map ([paper](https://ar5iv.labs.arxiv.org/html/2107.06011)): 16.7% success with no guessing job, 43.0% with one. I checked both on the page. An [older maze test](https://ar5iv.labs.arxiv.org/html/1611.03673) also won with guessing.
- **Why speed.** Ours, on an older body: told her true speed, the careful pilot went from 183 hard hits to 0 in 2,699 furnished trips. Its floor stayed the same (`race_ceiling/run_a26cf40.txt`). So speed fixes hits. Nobody has shown that it finds rooms.
- **Different for Belfy.** They had pictures. She has one beam, and most of the 48 things she must guess are things it can't show, like the way to the next room (guess).
- **Test that could prove it wrong.** Score each guess alone against always guessing the average, on homes she never practised in. If speed isn't clearly better than that, the guessing teaches her nothing. One average over all 48 can hide this.
- **Watch out.** Door school's try is 1 run against 1 run. Three told brains from the same recipe got 96, 68 and 70% (their number of tries differed too). So 1 run each can keep a bad idea or kill a good one. Use 3 each.
- **Touches.** `school.py`, about 10 lines. **Could replace.** The separate speed guesser in PLAN.md's first method, before anybody builds it.

### 3. Teach her memory over minutes, not 77 seconds

- **What.** Door school learns in pieces of 64 decisions, which is 77 s. A trip is 600 s and a half turn takes 42 s. So practice never directly links "I was in that room" to a choice 3 minutes later (worked out).
- **Number.** Measured, simulated houses, a robot that can't see ([paper](https://ar5iv.labs.arxiv.org/html/2301.13261)): 95% reached the goal with memory and about 0% without. It kept getting better up to about 1,000 steps of memory, and 256 steps wasn't enough.
- **Different for Belfy.** That robot always knew its exact place and direction, and had 2 billion practice steps. Without those, long memory may be worth little.
- **Risk.** Long pieces can make learning shaky ([paper](https://arxiv.org/html/2405.15384v1)).
- **Test that could prove it wrong.** Same number of tries, 3 runs each: 64 decisions with 1,024 Belfys, against 256 decisions with 256 Belfys. No more rooms means drop it. First, a free look: wipe a finished brain's memory every 77 s. If her rooms don't drop, she isn't using long memory yet.
- **Touches.** `HOW` in `school.py`, 2 numbers. **Could replace.** Nothing. If the wipe and the long pieces both change nothing, the memory itself may be extra.

### 4. Measure her push and turn first, and practise with bad readings and late moves

- **What.** Two real numbers from John's hanging test, steady speed and half turn time. Then practise close to them, with a sensor and timing that misbehave.
- **Number.** Measured, a real robot arm pushing a puck ([paper](https://ar5iv.labs.arxiv.org/html/1710.06537)): 89% with everything varied and memory, 0% with nothing varied and no memory. With all but one thing varied: 29% without timing changes, 25% without sensor noise.
- **Number.** Measured, a real small drone ([paper](https://arxiv.org/html/2412.11764v4)): push guessed 30% wrong gave 10.7 cm of error, and practice on a spread of pushes cut that to 3.5 cm. For weight, measuring alone gave 2.8 cm, and adding a wide spread made it 6.6 cm.
- **Different for Belfy.** Our push range is 8 times from weak to strong. Theirs was 30% either way.
- **What I found.** Door school practises half of its trips on the exact middle body, and never with strong sun or a broken reading (`fast.Trouble()` in `flock.py`). Each trip has one fixed delay. The arm's timing changed at every step.
- **Test that could prove it wrong.** Score the finished nose brains again with `--drawn`, then with sun and broken readings on. If rooms and hits stay inside their ranges, she doesn't need this practice.
- **Touches.** `flock.py`, about 8 lines. **Could replace.** The "half middle body" branch there, and most of the wide ranges once John has measured.

### 5. Take away free sliding along walls, and price a hit by our own rule

- **What.** In our simulator she keeps all of her speed along a wall when she touches it. Real foil may drag or stick (guess).
- **Number.** Measured, the same brains in a simulator and on a real wheeled robot ([paper](https://ar5iv.labs.arxiv.org/html/1912.06321)): brains had learned to cut corners by sliding. After sliding was turned off and the settings tuned, how well the simulator predicted real success went from 0.18 to 0.84, where 1 is perfect.
- **Different for Belfy.** A round balloon does slide a bit. So fly both ends, free sliding and none.
- **What I found.** Our players touch something 7 to 13 times a trip, for free. In door school a hard hit costs 0.05, the same as 25 cm of progress, and a room pays for 20 hits. The race allows 20 hits in 1,200 trips. So this pay teaches her to bump (worked out).
- **Test that could prove it wrong.** Fly wall, forward, random and one nose brain with sliding on and off, same 1,200 trips. If the order and the room counts hold, sliding isn't helping anyone.
- **Touches.** `fast.py` and `real_body.py`, about 8 lines each and a test. The hit price is 1 number in `flock.py`. **Could replace.** The separate slide count in the scores.

## Short answers to the other questions

- **A teacher that sees the map.** It fails when the pupil can't see why. Measured, simulated drone ([paper](https://arxiv.org/html/2412.09149v2)): plain copying 5 to 8%, a teacher that pays for moves the pupil can't follow 46%. Copying our wall rule is safe, because it only uses her nose.
- **A judge that sees the map, only in practice.** Door school has this already. In one test it was the only way to learn one task, and it gave no gain in others, two memory mazes among them ([paper](https://ar5iv.labs.arxiv.org/html/2105.11674)). A second team saw a smaller gain on memory tasks ([paper](https://ar5iv.labs.arxiv.org/html/2505.15418)). Keep it, but don't expect it to fix memory.
- **Pay.** Pay once a room, plus progress along the real walking path. That helped in one small maze, and in an easier one 3 of 10 runs never learned ([paper](https://arxiv.org/html/2611.30492)). Our progress pay can't be farmed by going in circles (worked out). Practise in still air, then test in `room_air.py`'s air beside "never moves".
- **How many trips and runs.** Two different questions:
  - *Is this one saved brain better than the rule?* 1,200 paired trips see a gap of 0.06 rooms (PLAN.md). Count by home seed: 1,200 trips on 3 levels are 400 seeds.
  - *Is this way of training better?* Runs decide. Measured ([paper](https://ar5iv.labs.arxiv.org/html/1904.06979)): 5 runs each see a gap of 1 spread 27% of the time and 2 spreads 77%. 20 runs see 1 spread 86% of the time.
  - Our three told brains got 96, 68 and 70%, a spread of 16 points, part of it maybe from unequal tries. If nose brains spread as much, then against a fixed rule, 3 runs need a gap of about 39 points, 5 need 19 and 10 need 11 (worked out). So 3 runs can only show a big win. Use 5 for the final two.

## What would fool us

- Scoring only on the middle body. The wall rule has a middle body built in, and half of practice is that same body. Decide on `--drawn`.
- The wind. It carries a Belfy who never moves into 0.19 rooms a trip.
- Our simulator is flat. Up and down drift isn't in it, and no brain here can fix it. PLAN.md says 0.1 g off keeps her height for only 20% of a trip.
- Glass, mirrors and sun. Our homes have no windows. One real drone with one nose sensor crashed 10 of 10 times, mostly into glass doors (our own notes, I didn't reopen it).
- "It flew for real" in balloon papers. One had 20 cameras telling it where it was ([paper](https://arxiv.org/html/2605.01289)). Another says air conditioning blew up to 1 m/s and blimps got stuck near it ([paper](https://arxiv.org/html/2503.03077v1)).
- Reading only the summary. The [drone test](https://arxiv.org/pdf/2301.12175) gives its best score, 83%, to random bouncing at the top, but to spiral laps inside (bouncing got 80%).

## Looked good, but not for her

- **Stop and look all round.** On that real drone it wasted most of the flight turning. A full turn takes her well over a minute of a 10 minute trip (worked out).
- **Spiral laps.** 83% of one room at 1 m/s, but it needs side sensors. At 0.1 m/s spiral and bouncing both got 35%, and she's slower than that.
- **Smart random walk.** 43% more floor in rooms with 1 m doors ([paper](https://arxiv.org/html/2607.25195)). It has 4 perfect beams and never flew for real.
- **Maps and heading for unseen edges.** They need her position, and she has none.
- **Paying for surprise.** The go straight rule beat it.
- **Taking the still Belfy's rooms off her pay.** Those rooms don't depend on her moves, so the best brain stays the same (worked out). Use it in the score table, not in the pay.

## Pages I couldn't open

- "Flying over the Reality Gap" (2006), the closest real blimp work: only its summary. It measured the blimp first and says the brains worked for real. I have no numbers.
- The six drone swarm paper and a 2007 blimp learning paper: only press stories and search results.
- I found no proper test of her sensor on glass, only forum posts in search results.
- The page reader keeps copies of PDFs by itself. It kept 3 today. I downloaded nothing else.
