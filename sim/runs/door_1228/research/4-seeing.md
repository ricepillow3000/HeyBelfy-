# Seeing what's really happening

28 December 2026. Simulator only. **M** = measured, **O** = opinion or guess.

## The answer, best gain for the cost first

1. **Make the empty hall test a locked gate.** `test_turn.py` already checks both of tonight's mistakes, but neither `lane.sh` nor `lane2.sh` runs it.
2. **Record trips and replay them from above**, with the map pilot's choice beside hers.
3. **Count why trips fail**, not only rooms.

Wrong physics can score better. With turning too slow, base_1 got 0.367. In the checker's rough copy that turned as drawn, it got 0.127 (M). In one [published case](https://ar5iv.labs.arxiv.org/html/1803.03453), a simulated arm reached its targets with its main motor off by mistake. Watching it showed the bug.

## Before any practice

Any red stops practice.

| # | Automatic check | Tonight's mistakes |
|---|---|---|
| 1 | Empty hall: top speed and turning within 10% of the drawn body | **Turning: yes** |
| 2 | Empty hall: time to half speed matches a sum from measured drag and weight, about 7 s | **Speeding up: yes** |
| 3 | Every body number names its source and which body it's for | Both, if filled in honestly (O) |
| 4 | Practice wind is below her slowest top speed | The 0.10 m/s wind: yes |
| 5 | Never moves, always forward, random and map pilot fly first. Map finds 0.60 rooms or more | Wind hits: yes. Physics: not surely |
| 6 | She fits the door and never overlaps a wall | No |
| 7 | Sensor reads right 0.5, 1 and 2 m from a wall | No |
| 8 | Tiny world, one door straight ahead: she learns it | No |

Check 2 needs a number from outside our code. Checking the code against our own guess would have passed the 77 seconds. [Georgia Tech](https://par.nsf.gov/servlets/purl/10212088) measured drag on a real blimp by pulling it with a known weight. Their model fit new flights by over 98% (M).

[This simulator test set](https://arxiv.org/html/2603.14634v1) has seven known answers, none with drag. Checks 5 and 8 come from [Andy Jones](https://andyljones.com/posts/rl-debugging.html) (O).

**During practice, two alarms.** Our log already prints how random her choices are. With 5 moves, fully random is 1.61. `door` ended at 1.47, or 91%. `calm` ended near 1.23, or 76% (M). Warn above 85% after 5 million moves (O). Also log how well she guesses her future points.

## The replay page

One web page, one trip, one slider.

- **Map from above:** walls, doors, her true outline and her path.
- **Beam:** a line as long as her reading. What it has swept stays light. That's what she could have known.
- **Two arrows:** her choice and the map pilot's.
- **Strip below:** speed, turning, reading, points and hits. Drawn speeds are marked, so slow physics stands out.
- **Top line:** why the trip failed.

**What we have:** `score.py` holds her spot, heading, reading and choice, and its `Map` pilot can be asked at the same moment. But it saves only rooms and hits. Record 20 trips: 5 best, 5 worst, 10 random.

**What won't fit as is:** `export_replay.py` checks the old round body and rebuilds the home, so take walls from the flown home. `film_trip.py` flies the older brain setup. Keep Godot for films.

[Rerun](https://github.com/rerun-io/rerun) is free and does much of this, but warns of breaking changes. Our own page is simpler (O).

## Failure kinds to count

One main reason per trip, first match wins:

1. Broken physics
2. Hit, and a Belfy who never moves got hit too
3. Hit, her own fault
4. Beam never crossed a door
5. Crossed one, didn't go
6. Went, got stuck at the frame
7. Circled
8. Mostly stood still
9. Other

[One team](https://ar5iv.labs.arxiv.org/html/2104.04112) read failed trips by hand, then wrote rules that agreed over 80% of the time (M, simulator). [Another](https://ar5iv.labs.arxiv.org/html/2301.07302) sorted 592 and found about 36% were the test's fault, not the robot's (M, simulator).

## Tests, each under an hour

| Idea | Pass line | Proves it wrong |
|---|---|---|
| Gate | Put both old mistakes back: both go red. Today's body is green | Either slips through |
| Replay | Someone new spots both from replays in 5 minutes | They can't |
| Kinds | Rules match hand labels on 40 of 50 trips | Fewer match |

## Judging few runs

Show every run. Even 5 runs can [mislead](https://arxiv.org/html/2108.13264), and ranges from 3 runs look too sure (M, video games). Two runs can drop an idea, not crown one (O).

## Research team rules

1. **Use 3 to 5 helpers, only for separate questions.** Helpers [beat one agent by 90%](https://www.anthropic.com/engineering/multi-agent-research-system) on research, using about 15 times a chat's tokens (M, the company's own test).
2. **One helper for step by step work.** Teams did [39 to 70% worse](https://arxiv.org/html/2512.08296) on one planning test (M).
3. **One lead checks everything.** Mistakes grew 17 times without one, 4 times with one (M, same paper).
4. **Check with a run, not a reread.** Older models often got [worse](https://ar5iv.labs.arxiv.org/html/2310.01798) fixing their own answers without outside facts (M).
5. **The checker uses another method, before seeing the answer.** When two models are both wrong, they [agree 60% of the time](https://arxiv.org/abs/2506.07962) on one test (M).
6. **Check the goal too.** That raised one team's success by [15.6%](https://arxiv.org/html/2503.13657) (M).

## Couldn't find

- Measured time saved by replays or gates.
- A ready simulator drag test for slow blimps.
- The best helper count for our work.

I read these through a tool that sums pages up, several only in part, and only the abstract of the 60% paper. I read the blimp numbers directly.
