# Belfy's true outline in the fast simulator, 28 December 2026

**The fast simulator now flies her real shape. Today's plan with its flaps finds 0 new rooms through a 0.71 m door, as Test 5 in `../blueprint-1228/RULE.md` said it should.** All of this is simulator only. She has never flown, and nothing here was practised.

## Test 5, the first look

New rooms in a 10 minute trip. Homes 45000 to 45199 in 3 sizes, so 600 trips a box. Still air, saved brains that practised as a bare ball. Everybody starts in the same spot facing the same way, in the same light.

| Shape from above | Brain | 0.71 m door | 0.80 m door | 0.90 m door |
|---|---|---|---|---|
| Bare 0.70 m circle | base_1 | 0.880 | 0.958 | 1.010 |
| | base_2 | 0.800 | 0.908 | 0.965 |
| Today's plan with flaps, 0.90 m wide | base_1 | **0.000** | **0.000** | 0.288 |
| | base_2 | **0.000** | **0.000** | 0.232 |
| Two 28 inch stacked, one 0.54 m circle (*) | base_1 | 0.828 | 0.948 | 1.005 |
| | base_2 | 0.817 | 0.858 | 0.952 |
| Two 28 inch in a line, 0.54 by 1.08 m (*) | base_1 | 0.407 | 0.493 | 0.557 |
| | base_2 | 0.392 | 0.450 | 0.538 |
| Any shape, never moves | none | 0.000 | 0.000 | 0.000 |

(*) **Not her real push.** These two fly with the push, drag and turning of one 36 inch balloon with 4 flaps. Only the outline is theirs.

The give or take is 0.04 to 0.08, counted over homes.

| Trips with any way to a new room | 0.71 m | 0.80 m | 0.90 m |
|---|---|---|---|
| Bare circle, and both 28 inch shapes | 100% | 100% | 100% |
| Today's plan with flaps | 0% | 0% | 99.7% |

Hard hits: 0 for the bare circle and both 28 inch shapes, in 3,600 flown trips each. Today's plan had 5 in 3,600 (1 at 0.71 m, 4 at 0.80 m, all base_2). That's over the line of 1 in 1,000.

What it says:
- Today's plan can't leave the room through a normal bedroom door. At 0.90 m she squeezes through on a slant or sideways, where she's only 0.81 m.
- The smaller stacked circle scores about the same as the bare 0.70 m circle, not better. For these brains, finding the door is the hard part, not fitting through it.
- The long pair fits, and finds about half as many rooms. These brains never practised with a long body, so this isn't its best score.

## The one setting

`new/tree/runs/real_body/outline.json`. Add the new shape under `shapes` as a list of circles, each `[meters ahead, meters to her left, radius]`, and put its name in `flies`. A shape with more than one circle also needs `gyration_m`, how far out her weight sits when she spins.

It says `ball` now, so old scores still repeat. **Change `flies` before any practice, or she practises as a bare ball.** You can also ask for one by name: `town(homes, doors, "two_28_stacked")`.

## The checks

RED, with the shape read in but still flown as a bare ball (`red.log`): 20 failed, 7 passed, counting only the door, wall, nose and whole body checks. Today's plan flew through 0.71 m and 0.80 m doors, and sat 0.18 m inside walls.

GREEN (`green.log`): 53 passed. Two checks on bumps came after that, and both pass (`bump.log`).

1. One 0.349 m circle flies like the old simulator to the last digit: 60 homes, 4 sets of 300 decisions, every number.
2. Doorway pushes, held at one heading. A 0.70 m circle passes 0.71 m and stops at 0.69 m. The long pair passes 0.71 m nose first and not sideways. Today's plan doesn't pass 0.71 or 0.80 m at any of 16 headings.
3. 200 random flights for each shape: nobody was ever inside a wall. The deepest was a rounding error.
4. Mirrored and turned flights match, 6 homes for each shape.

Checks 1 and 4 already passed before the change, because the ball was right. So I planted mistakes to see if the checks notice. All 3 were noticed: a wall a trillionth of a meter off, right flaps bumping on the left side, and a bump that turns her the wrong way (`plant.log`, `plant_first.log`). In `plant.log` that last one says MISSED, because its check wasn't in the file yet.

The older tests of the parts I changed still pass: 101 passed (`old_tests.log`). That's all of `test_fast.py` and part of `test_door_school.py`. I left out 87 others, mostly ones that practise a brain, since practice is off for now.

## Speed

The simulator alone, no brain, 1,024 Belfys, two rounds each:

| | Million moves a minute | Time for a move against the old one |
|---|---|---|
| Old simulator | 3.2, 3.2 | |
| Bare circle | 2.9, 3.2 | 1.09 times |
| Two 28 inch stacked | 3.0, 3.2 | 1.09 times |
| Two 28 inch in a line | 2.5, 2.7 | 1.28 times |
| Today's plan with flaps | 1.9, 2.0 | 1.65 times |

Practice runs at about 1 million moves a minute with the brain's own work counted. From these times it should lose about 3% with one circle, 8% with the long pair and 17% with today's plan. That's worked out, not timed. Other jobs were running at the same time.

## What's simplified

- Each flap is the whole circle it can sweep, always. A resting flap takes up less room, and real film bends.
- The map of the way uses one circle as wide as she is at her narrowest. "No way" can be trusted. "A way" can't always: she may need to turn in a spot that's too tight. Today's plan at 0.90 m has a map width of 0.81 m, but she's 0.90 m nose first.
- For the long pair the map also says "you're there" up to 0.27 m early, when she's nose first. A room still only counts once her whole body is in it.
- A bump is soft and slippery. Off her middle it also turns her. The old rule for several balloons in `real_body.py` just stopped her turning. A long body touching a wall could then barely turn away, so I didn't reuse that part. How hard it turns her rests on a guess.
- If she's wedged on two sides at once, she stops for that moment.
- Only the nose sensor sits right on a long body. A second sensor would need its own spot.

## Not proven

- Anything about the real Belfy. Every size, push and turn is a guess until she's built and measured.
- How the two 28 inch shapes really fly.
- The winner's lines in Test 5. They need practice, two seeds and moving air.
- That practice runs with the new outline. I didn't start any.
- `fast.py`'s single trip version still flies one ball only.
- Nobody else has checked this yet.

## How to run it

Everything is in `C:/Users/john4/AppData/Local/Temp/claude/s/219604926906/scratchpad/door-body-1228`, always through `slot.py`:

- `slot.py -m pytest test_outline.py` runs the checks, about 7 minutes.
- `slot.py fly.py` prints the table. Finished flights are kept in `flown_*.npz`, so move those away to fly again.
- `slot.py speed.py new two_28_stacked` times one shape.

That's a temporary folder. The changed files, the checks and the logs are copied to `files/` here.
