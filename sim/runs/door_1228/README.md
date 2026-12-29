# Getting Belfy through a real door, 28 December

Simulator only. She has never flown. This is work in progress, so some of it is wrong and says so.

**Where we are:** she finds about 0.34 new rooms a trip after practice, a pilot that knows the map finds 1.95. With a perfect "the door is there" note she finds 1.07 and 0.93. She can't have that note in real life, so a spotter that uses her own sensor comes next.

**Read this first:** the drag in these scores (0.0171 N per m/s) is about 5 times too strong at her speed. See `practice/CHECK.md`. This body is called w3. A newer one with speed squared drag, w4, isn't in here yet. Treat every score here as a comparison, not a promise.

## Try it yourself

You need Python 3.14, the one we used. From the top folder of this repo:

```
python -m pip install numba==0.68.1 numpy==2.5.5 gymnasium==1.4.0
cd sim/runs/door_1228/simulator
```

Practice also needs `torch==2.15.0`. If you have a graphics card, use the install line from pytorch.org for it.

1. Score a brain, then the pilot that knows the map:

```
python score.py calm_1 map
```

2. Score the brain that gets the perfect door note:

```
python score.py sure_1
```

3. Practise a brain of your own. This one goes on from `calm_1`:

```
python practise.py mine
```

Then score it with `python score.py mine_1`. It won't replace a brain you already have, so pick a new name each time.

This copy doesn't ask our score book first. Treat your scores as play runs, not as results.

| Pilot | New rooms a trip, 0.71 m door, still air, 1,200 trips |
|---|---|
| `map`, knows the whole map | 1.954 |
| `sure_1`, gets the perfect note | 1.073 |
| `calm_1`, only her own sensor | 0.338 |
| `forward`, always forward | 0.186 |
| `never`, never moves | 0.000 |

**How long it takes** (8 core PC, often busy with other work):

| Job | Time |
|---|---|
| Building the 400 homes, every time you start `score.py` | about a minute |
| Scoring one pilot, no graphics card needed | 10 to 40 seconds |
| Practice, 12 million moves, on an RTX 5080 | about 5 minutes, plus a minute for the homes |
| Practice without a graphics card | 15 hours or more. That's a guess from a 12 minute try with only 0.13 million moves, on a very busy PC |

Good to know:

- Add `--homes 40` for a quick look, `--air 0.05` for room air in m/s, or `--door 0.80` for a wider door.
- `python practise.py mine --note` practises with the perfect note.
- On a graphics card, practice prints a long warning about RNN memory. It's harmless.
- Our own practice started from an older brain that isn't in here, so yours won't match ours.
- We only ran it on Windows. On another kind of computer a few trips may end differently, and then the exact test in `test_simulator.py` can fail.

**What's in `simulator/`:** `flight.py` moves her and reads her sensor, `crew.py` has the w3 body and builds the homes, `pilots.py` picks the moves, and `score.py` and `practise.py` are the two you run. `brains/` has `calm_1` and `sure_1`. Both practised in the old w3 body, and `sure_1` needs the simulator's perfect note. The homes come from `sim/python/homes.py` and the sensor numbers from `sim/runs/sim_to_real/sensor.py`.

**How it differs from `sim/runs/real_body`:** straight line drag, flippers that push less the faster she goes, moves that land a bit late, a sensor that adds up all the light it gets back, and a rounder, narrower body, 0.54 m wide.

## The notes

| Folder | What's inside |
|---|---|
| `simulator/` | The code and two brains, see above |
| `team/` | One page with the facts, the four versions of the body and who does what |
| `plan/` | Every pass line, written before its run, and what happened |
| `shape/` | Why two 28 inch balloons stacked, 0.54 m wide, for a 0.71 m door |
| `body_outline/` | Notes on using her true outline in the simulator |
| `practice/` | Practice and scoring logs, results and the second check |
| `door_note/` | The perfect door note: its rules, practice logs and scores |
| `farther_credit/` | Points that reach further back. It didn't help in run 1 |
| `research/` | What we read, which sources we opened ourselves, what to try next |

**How she learns:** PPO with an LSTM of 128, 1,024 copies at once, 12 million moves. One front distance sensor, one choice every 1.2 seconds.

**Not in here yet:** the spotter that uses her own sensor, the body outline and shape scripts, and the other brains.

**Good places to push back:** the drag and push numbers, whether room air of 4 to 10 cm/s beats her top speed, and what she does once her nose turns away from a door.
