# The way we simulate Belfy now

Since 30 December 2026, new flying work starts here. Belfy practises in our own fast simulator on the graphics card. Then we fly the same brain in full 3D in Newton, a free physics engine from NVIDIA and others, and watch it live.

Everything here is a simulation. The real Belfy hasn't flown yet, and most of her body numbers are still guesses. `body.json` says where each one comes from.

| File | What it does |
|---|---|
| `fly.cu`, `bodies.py`, `body.json` | The fast simulator: x, y and heading for thousands of Belfys at once |
| `practise.py`, `brain.py` | Her practice and her brain |
| `score.py`, `speed.py` | The exam of 1,200 saved trips, and how fast it runs |
| `belfy3d.py` | The same body in 3D, with height, tilt, floor and ceiling |
| `score3d.py` | The same exam in 3D |
| `live.py`, `scene.py` | The live window |
| `flat_path.py`, `test_match.py` | Do the two simulators fly the same path? |
| `test_look.py`, `test_new_flights.py` | Is everything drawn where she'd bump into it or see it, at her true size, can you find her in the whole home, does she rest when her chip says so, and does practice only learn from her own flights? |

## Get it running (Windows with an NVIDIA card)

Her brains and the homes are in the private vault, because this project is public. Get them once, from this folder:

```
gh release download belfy-sim-2026-12-30 -R ricepillow3000/second-brain-vault -p "homes_*.npz" -p "p_*.json" -p "flat_path.npz"
```

The 3D part needs its own Python 3.12 with `newton` 1.9.0, `pyglet`, `imgui-bundle`, `pillow` and `pytest`. The fast part uses `sim/.venv` with the graphics card version of torch.

| To do this | Run this | With |
|---|---|---|
| Watch her fly, with sofas, tables and beds too | `python live.py --row 7` | Newton |
| Score a brain | `python score.py mega-still_1` | `sim/.venv` |
| Score it in 3D | `python score3d.py mega-still_1` | Newton |
| The same with low furniture | `python score3d.py mega-still_1 --label furniture --body furniture=1` | Newton |
| Check the two match | `python -m pytest test_match.py` | Newton |
| Practise | `python practise.py NAME SEED` | `sim/.venv` |
| Watch her learn from nothing | `python practise.py blank-long 4 --moves 150 --start blank --marks 0 3 10 25 50 100 --body air=0.0`, then `python watch.py blank-long 4` and open `scores/blank-long.html` | `sim/.venv` |
| Fly by her real chip's rules | add `--body share=0.35 rest=5`, or tick the box in the window | `score.py`, `score3d.py`, `practise.py` |
| Let moving air carry her | add `--body carry=1` | `score.py`, `practise.py` |
| Practise like today's best brain | `python practise.py NAME SEED --moves 480 --start real-chip_1 --calm 0.33 --guess 2 --body share=0.35 rest=5 air=0,0.05 carry=1 pay_hit=0.3`, then 60 more from that brain with `pay_hit=1` | `sim/.venv` |

Run `python flat_path.py` with `sim/.venv` once before `test_match.py`. It makes the three paths that test needs.

Before the first practice, add this simulator to the score book with `sim/python/score_book.py world`. Then plan each idea there first.

## Where we are, 31 December 2026

All simulated. She has never flown. Every row flies by her real chip's rules.

**Her brain got better today.** New rooms found in a 10 minute trip, 1,200 trips in full 3D, scored by a judge who didn't build it:

| | Best brain before | New best brain |
|---|---|---|
| Still air | 1.43 | 1.66 |
| Air moving at 3 cm/s | 0.60 | 1.03 |
| Air moving at 5 cm/s | 0.35 | 0.59 |

- **What changed:** while she practises, her memory also has to guess where the air pushes her and where the next room is. When she flies she only gets her own sensor, as before.
- **Still behind:** in the fast simulator, a pilot that knows the map finds 1.96, 1.62 and 1.12. The new brain finds 1.66, 1.06 and 0.60.
- **Hard hits:** no more than our limit allows, but at 5 cm/s she still has about 3 a trip.
- **Big if:** if the real Belfy turns much slower than our simulator says, the new brain loses to the old one in still air. Nobody has measured her turning, so film that first. We keep the old brain as a spare.

**Her seal swim looks promising.** It's a new stroke and glide, flown by a simple program, not a brain. In a fresh judge's flights she got through a doorway in still air at least 95 times in 100 at every weight. In air moving at 5 cm/s it was 2.5 in 100 at best. The judge hasn't given a final verdict yet, and the code isn't here yet.

**Older scores, with a faster stroke her chip doesn't use:** 1.69 in the fast simulator and 1.68 in 3D, in still air.

**Next:** practise with slower turning, find out what goes wrong at the door in moving air, and measure the real Belfy at a desk (`DESK-HOUR.md`).

## What it can't tell us yet

- **Her height.** Just 0.1 g too heavy or too light and she leaves her height. With furniture on and air moving at 5 cm/s, 141 of 1,200 trips also went more than 5 cm off her height, mostly after she touched a TV.
- **Moving air.** The 3D one lets air carry her along. The fast one only does with `carry=1`, and then the two fly the same path within 1 cm. How air really moves in a home is still a guess.
- **Her real speed and turning.** We need to film the real Belfy and fit the numbers.
- **Her nodding.** The 3D one shows about 7 times less nodding than our other sums do, so don't use it to say how nodding blurs her sensor.
- **Bumps.** In 3D she bounces off walls a little (9 to 16% of her speed at 6 cm/s). That's a leftover of the engine, not a measured number.
- **Her real chip.** With her chip program as it is and a laptop program that lets her rest after each minute, the same brain finds about 1.07 rooms, not 1.7. Before that fix it was 0.30. Practising with her chip's own rules brings it to about 1.46 in still air, but only 0.37 in 5 cm/s air. Those brains are made for her 0.35 stroke, so practise again if the chip changes.
