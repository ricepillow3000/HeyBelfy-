# One blueprint for Belfy (HB-436), 28 December 2026

Written before any code or flight. Everything here is simulator only. She has never flown.

## John's prompt as an engineering brief

**Goal.** Build one machine-readable description of Belfy that every helper and every simulator uses. Train her with reinforcement learning (PPO with a memory) over what we don't know yet, and shrink the gap between simulator and real life one measurement at a time.

**What "she can't tell the difference" means as a test.** A judge program hears short clips of sensor readings and says "simulator" or "real". 50% right means it can't tell. `sim_to_real/judge_real.py` already does this for her nose sensor. It needs real recordings, and there are none.

**What can't be claimed.** Without real recordings nobody can say the simulator matches real life, however good the scores are.

**Needs**
1. One source: each number has one home, a unit, a value, a low and a high, GUESS or MEASURED, a source, and how to measure it.
2. A check fails when code and blueprint disagree.
3. Every result carries the blueprint's fingerprint, so two helpers can see they used the same Belfy.
4. A list, sorted by flights, of which guess changes her score the most. That's the order to measure in.
5. RL practice that covers the guesses, tested on hidden pretend-real bodies.

## Three ways to make the blueprint

| Idea | Good | Bad |
|---|---|---|
| A. Grow `body.json`, add a check and a page made from it | Loader, labels and tests exist | Some numbers still live in code, so the check has to watch those |
| B. A standard robot file (URDF, SDF) | Known tools | No place for guess or measured, nor for air, balloons and sensors like ours |
| C. A written design document | Easy to read | Goes stale. Nothing fails when it's wrong |

Pick: A.

## Test 1: which guess matters most (no learning)

Brains `base_1` and `base_2` from HB-430, both saved. Homes 45000 to 45399, 3 sizes each, one start, 10 minute trips. The middle body, then one number at a time at its low and at its high. Same homes, starts, air directions and light every time. A number matters when both brains move the same way and the mean change is over 0.05 rooms. This orders the to-do list. It isn't a pass or fail.

## Test 2: does practising on the blueprint help (RL)

Two hidden pretend-real bodies, picked by a different helper inside the blueprint's ranges and not shown to me until the brains are saved. All brains start at `nose_3`, 12 million moves, today's points, two seeds each.

| Brain | Practises on |
|---|---|
| plain | today's practice (`base_1`, `base_2`, already saved) |
| wide | the blueprint's full ranges |
| measured | the hidden body's numbers, give or take 10%, as if we had measured her |

Scored on the hidden bodies, homes 45000 to 45399, 2 starts.
- Line 1: wide beats plain by 0.05 rooms or more on the mean, and both seeds beat plain's mean.
- Line 2: measured beats wide by 0.05 rooms or more on the mean, and both seeds beat wide's mean.
- Hard hits: no more than 1 in 1,000 trips.
Two seeds can drop an idea. They can't prove a win.

## Test 3: the check works

Planted mistakes: a changed number in code, a changed number in her chip's program, a missing range, an old page. Each has to fail with a message naming the number.

## Limits

2 simulators at a time through `slot.py`, low priority, since John's game is running. Homes 2000 to 2199, 47500 to 47899, 48200 to 48599 and 50000 up are never built. Nothing gets pushed without John's yes.

# Added 28 December, after John said "Doors matter now"

Written before any sums or flights for this part. The queue for Test 2 was stopped before it began, because it would have practised on the wrong width. Test 2 runs later, on the shape that wins here. Test 1 goes on.

**Problem.** Today's design is 0.90 m wide flapping and 0.81 m still (worked out). A bedroom door is about 0.71 m open. The simulator flies a bare 0.70 m ball through 0.90 m doors, so its room scores don't count for real doors.

## Test 4: the shape (sums)

Every shape has to meet all of these, flaps in motion included:
- Widest point 0.61 m or less, so 5 cm is free on each side of a 0.71 m door.
- 3 g or more to spare with the heaviest parts list.
- She can back away from a wall and turn both ways.
- Middle top speed 5 cm/s or more at the power she'd use.
- She hangs the right way up and level by herself.
Tie breakers, in order: parts John already owns, fewer motors, looks like a seal. Propellers are shown for comparison only. That's John's call.

## Test 5: real doors (flights)

The winner and today's shape at 0.71 m, 0.80 m and 0.90 m doors, body length and flaps counted. Same homes, starts and light.
- Today's shape with its flaps counted should find about 0 new rooms at 0.71 m. If it doesn't, the simulator is wrong.
- The winner, after RL practice, finds 0.30 new rooms or more a trip at 0.71 m in still air, and 0.10 or more over a Belfy who never moves in moving air. Two seeds, and both pass.
- Hard hits: no more than 1 in 1,000 trips.

# Test 4 result, 28 December

Stacked 28s with 2 big flippers stays the pick, but **Test 4 isn't passed**. A different helper redid the sums: width 0.54 m and backing up agree. The 5 cm/s speed line isn't proven (4.1 to 5.7 cm/s once the belly can swing), and spare weight is 2.8 g, a fail, unless the Pico sits at the nose (4.4 g). Details: door-shape-1228/check/CHECK.md.
Flights and practice for this shape use top speed 0.03 to 0.057 m/s (about 3 with a floppy joint, up to 5.7), not one number.

# Test 5, the practice part, written before any score (28 December)

Body: two_28_stacked outline, one circle of 0.271 m. Every trip draws her push, drag, turning (0.14 to 0.71 rad/s), spin up, top speed (0.03 to 0.057 m/s), flap fold, light, delay and room air (0 to 0.10 m/s). `door` = 12 million moves from nose_3, seeds 1 and 2, doors 0.71, 0.80 and 0.90 m. Compared with base_1 and base_2: same start, same number of moves, practised on the old round body at the doors in HB-430.
Score: scripts score.py, homes 45000 to 45399 (never practised in), same bodies and starts for everybody, doors 0.71 and 0.80 m, air 0, 0.05 and 0.10 m/s.
Pass at 0.71 m, both seeds: 0.30 rooms or more in still air, 0.10 more than a never moving Belfy at 0.05 and at 0.10 m/s, hard hits 1 in 1,000 trips or fewer. Practice earns its place only if both door seeds beat both base brains at 0.05 m/s air. Hits get reported for every air speed.

## Result, and why (written before the next runs)

`door` FAILED. At 0.71 m: 0.102 and 0.288 rooms in still air against 0.411 and 0.493 for the brains that didn't practise there. Kept: nothing.
Guess at the cause: wind she can't fight pushes her into walls, each hard hit costs as much as a room pays, so being careful pays better than exploring. Signs: 362 hard hits a million moves against 0 in the old practice, points near 0.1 against 1.17, and her choices got more random, not less.
Three runs to test that guess, 2 seeds each, 12 million moves, score.py at 0.71 m:
- `calm`: practice air 0, everything else drawn as before.
- `half`: practice air 0 to 0.05 m/s.
- `wind`: air 0 to 0.10 as before, but one middle body.
If wind is the cause, `calm` beats `door` by a lot and `wind` stays bad. If the slow, bendy bodies are the cause, `calm` stays bad and `wind` recovers. A run is only worth keeping if both seeds beat both base brains at the same air.
These homes have now been looked at more than once, so any winner needs one last score in 47100 to 47499.

## Turning was wrong, so the scores above are for the wrong body (28 December, before the next runs)

A different helper found that she really turned at 0.024 to 0.128 rad/s, not the drawn 0.14 to 0.71. Cause: the flap model still had the old body's flaps (17 cm, 0.54 m out, 35% push) and my power limit cut turning too. Now: 22 cm flippers, 0.12 m out, 25% push, and push and turning are worked out so she reaches what was drawn. RED: turning 66 to 92% too slow. GREEN: within 2.1%. All `door`, `calm` and base scores before this line are only history.
New runs in door-practice-fair, 2 seeds each, 12 million moves: `door` (air 0 to 0.10), `half` (0 to 0.05), `calm` (0). Scored at 0.71 m beside both base brains, a never moving Belfy and one that always flies forward.
Changed on the checker's advice, before any new score: she must also beat always forward by 0.10 at 0 and 0.05 m/s air. The hard hit line, 1 in 1,000, is judged at 0.05 m/s air, since in still air she's too slow to hit hard, and at 0.10 m/s even a never moving Belfy gets hit. A winner flies 3,000 trips or more in 47100 to 47499 for its last score.

## All 6 fixed-turning runs FAILED, and the wind guess was wrong (28 December, written before the next change)

0.71 m, still air: base 0.129 and 0.121, always forward 0.136, calm 0.095 and 0.158, half 0.188 and 0.106, door 0.064 and 0.114. No arm passes, and `calm` didn't recover, so wind isn't the main cause.
New cause, checked with numbers first: her drag. The simulator slows her with speed squared, 0.19 to 0.34 per m, a guess for the 36 inch body. At 4.5 cm/s that takes about 77 s to speed up or stop. Georgia Tech measured drag that grows straight with speed on a blimp her size, 0.0125 N per m/s ([source](https://par.nsf.gov/servlets/purl/10212088), via FLIGHT.md). For the stacked pair that's worked out as 0.0171 N per m/s on 0.177 kg, 0.097 a second, about 10 s.
Change: drag straight with speed, 0.064 to 0.113 a second. Nothing else changes. Check: half of top speed within 15 s, seen failing first.
Then, before any practice: base brains, never, always forward, and a pilot who knows the map, all on the same trips. If the pilot can't find 0.60 rooms at 0.71 m in still air, the body is the limit and practice waits. Otherwise 2 seeds of `door` practise, judged by the lines above.

Drag check: RED 12 to 39% of top speed after 15 s, GREEN 68 to 93%. Map pilot on 300 trips at 0.71 m, still air: 1.94 rooms, 0 hard hits. Over 0.60, so the body can do it and practice goes ahead.

## `door` in the corrected body FAILED too (28 December, written before the next runs)

0.71 m, still air: door 0.046 and 0.028, base 0.181 and 0.186, always forward 0.186, map 1.954. At 0.05 m/s: door 0.176 and 0.172, never 0.168, forward 0.246, map 1.537.
What the log shows: about 3,000 hard hits a million moves and points of -1.1 a trip. At 0.10 m/s air a Belfy who never moves gets 9,815 hard hits in 1,200 trips, and even the map pilot gets 9,400. That wind is faster than her top speed of 0.03 to 0.057, so the hits aren't her fault and she learns to do little. My earlier test that cleared the wind was in the sluggish body, which hardly got blown around, so it doesn't count here.
Last two arms tonight, 2 seeds each, 12 million moves, corrected body: `calm` (air 0) and `gentle` (air 0 to 0.03 m/s, her slowest top speed). Scored at 0.71 m in 0, 0.03 and 0.05 m/s air beside the same baselines.
Pass, both seeds: 0.30 rooms or more in still air and 0.10 over always forward at 0 and 0.03. Hard hits at 0.03: 1 in 1,000 trips or fewer. If neither passes, plain practice stops here and the door spotter is next, because her brain can't tell where doors are.

## calm and gentle: neither passes (28 December)

calm 0.338 and 0.346 in still air, over both lines there. At 0.03 m/s 0.289 and 0.266 against always forward 0.195, so +0.094 and +0.071, under the 0.10 line, with 81 and 92 hard hits. gentle 0.270 and 0.260, under 0.30. The map pilot itself has 112 hard hits at 0.03, so that hit line may be impossible. A checker looks at it. The line stays until then.

## `far`: credit that reaches further (written before the run)

One change from `calm`: `smooth` (the 0.95 beside GAMMA in practise.py) becomes 0.99. Credit then reaches about 80 s in place of 22. Idea 3 of the playbook. 2 seeds, 12 million moves, still air practice.
Pass: both seeds 0.44 rooms or more in still air at 0.71 m. Dropped if the average is under 0.38. In between: not settled, two more seeds.

## `look`: look first, then go (written before the run, waits for the door note in door-note-1228)

From research-1228/1-doors.md, idea 1. No practice: she turns slowly on the spot, stops when the note says doorway, flies at it. First with the simulator's true note, still air, 0.71 m, 1,200 trips, homes 45000 to 45399.
Pass: 0.64 rooms or more with the true note. Under that it's dropped. If it passes, the real spotter's note has to add 0.10 over the same brain without the rule, both runs, whole 95% range above 0, no more hard hits.

## My drag fix was wrong at her speed (28 December)

The straight line from the 36 inch blimp gives about 5 times too much drag at 4.5 cm/s. My own sum agrees with the checker: front of the pair 0.28 m2, Cd 0.45, so 0.0034 N per m/s at 4.5 cm/s against 0.0171. New world w4: speed squared, drag area 0.08 to 0.22 m2, push worked out from the flippers and not fitted to a drawn top speed. Scores in w3 stay as history. No new practice until w4 passes its tests. `far` run 1 is 0.333, under its 0.44 line.
