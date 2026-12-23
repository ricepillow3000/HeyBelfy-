# The search for a better 36 inch brain (HB-399)

I didn't find a trained brain worth swapping in. A simple hand written pilot sees more floor, but it bumps more. Today's brain stays in charge.

Everything here is from practice houses. The sealed test houses were not touched.

## The scores

100 practice houses (10200 to 10299), one 3 minute trip each. Floor is square meters seen per trip. Hits are hard bumps in 100 trips.

| Player | One room, calm air | Full home, calm air | One room, drafty | Full home, drafty |
|---|---|---|---|---|
| Today's brain | 7.61, 2 hits | 4.57, 0 hits | 7.33, 11 hits | 4.48, 8 hits |
| Simple pilot | 10.60, 4 hits | 5.47, 4 hits | 9.07, 23 hits | 4.88, 23 hits |
| Random moves | 6.27, 0 hits | 4.08, 0 hits | 6.61, 17 hits | 4.33, 13 hits |
| Always forward | 9.37, 28 hits | 5.17, 8 hits | 8.27, 49 hits | 5.11, 38 hits |
| Does nothing | 5.33, 0 hits | 3.27, 0 hits | 6.28, 9 hits | 4.18, 7 hits |

Calm is a 0.05 m/s draft. Drafty is 0.10. One room is level 0. A full home is level 9.

- The real sim flew both calm columns and the first three drafty rows for one room. The fast copy printed the same numbers on all of those lines. The rest of the drafty numbers come from the fast copy alone, because the real sim was too slow to finish in time.
- Doing nothing already sees 5.33, because the draft carries her around. So today's brain only adds about 2.3 in a calm room.
- Nobody explores a home yet. In full homes every player visits about 1.0 to 1.2 rooms a trip. That is the biggest thing to fix.

## What worked

- `rule.py`, the simple pilot. It goes forward, backs up until she nearly stops, turns to the open side, stops the spin and goes again. It only uses her two distance readings and her own last moves.
- Remembering her own moves to guess her speed and spin. Without stopping the spin first, she saw much less floor.
- `fast.py`, the fast copy of the sim. `test_fast.py` checks it against the real one at every step.

## What didn't work

These are the last helper's numbers, from its own older fast copy and other practice houses. I did not run them again.

- 11 minutes of extra training for today's brain: 8.22 in a calm room and 4.75 in a full home, still behind the pilot.
- Training from zero with a speed guess and a memory of distances: worse than that after 12 minutes.
- Copying the pilot first, then training: the copy was as good as the pilot, and training then made it worse in a single room.
- Turning left first, capping her speed and turning for longer: no clear gain.

## Why the hits stay

`why_hits.py` flew the pilot on 200 practice trips for each line below.

| Home | Draft | Hard hits | Where neither sensor points |
|---|---|---|---|
| One room | none | 0 | 0 |
| One room | 0.05 | 5 | 5 |
| One room | 0.10 | 40 | 39 |
| Full home | none | 7 | 7 |
| Full home | 0.05 | 12 | 12 |

So 63 of 64 hits were on a wall or furniture she couldn't see. In one room, all of them came with the draft: my best guess is that it pushes her sideways or backward, and she can't feel it. In a full home she also clips things beside her with no draft at all. I stopped before the full home line at 0.10, because the PC was too busy.

## Before it flies for real

- Her left sensor isn't wired yet, and I didn't test the pilot with only the front one.
- It guesses her speed from `body.json`, and those numbers are still guesses until we measure her.

## What to try next

1. Try a sensor on her right or back in the sim before buying one, and see how many hits go away.
2. Pay a new brain for reaching new rooms, not just new floor.
3. Start training from the pilot's moves, with longer runs in `fast.py`, and only keep a brain that beats the pilot on floor and today's brain on hits.
4. Measure her real push and drag, then score everybody again.

## Run it again

```
HOUSES=100 python sim/runs/real_body/score.py practice judged drafty
FAST=1 HOUSES=100 python sim/runs/real_body/score.py practice judged drafty
python sim/runs/real_body/proof/brain-search/why_hits.py
```
