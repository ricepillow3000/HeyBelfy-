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
| `two.py` | Her two balloon seal pup, from the two balloons we have. Only drawn, she still flies like the round body |
| `flat_path.py`, `test_match.py` | Do the two simulators fly the same path? |
| `test_look.py`, `test_two.py`, `test_new_flights.py` | Is everything drawn where she'd bump into it or see it, at her true size, can you find her in the whole home, does she rest when her chip says so, and does practice only learn from her own flights? |

## Get it running (Windows with an NVIDIA card)

Her brains and the homes are in the private vault, because this project is public. Get them once, from this folder:

```
gh release download belfy-sim-2026-12-30 -R ricepillow3000/second-brain-vault -p "homes_*.npz" -p "p_*.json" -p "flat_path.npz"
```

The 3D part needs its own Python 3.12 with `newton` 1.9.0, `pyglet`, `imgui-bundle`, `pillow` and `pytest`. The fast part uses `sim/.venv` with the graphics card version of torch.

| To do this | Run this | With |
|---|---|---|
| Watch her fly, with sofas, tables and beds too | `python live.py --row 7` | Newton |
| See her two balloon seal pup (shape only) | `python live.py --row 77 --body spare` | Newton |
| Score a brain | `python score.py mega-still_1` | `sim/.venv` |
| Score it in 3D | `python score3d.py mega-still_1` | Newton |
| The same with low furniture | `python score3d.py mega-still_1 --label furniture --body furniture=1` | Newton |
| Check the two match | `python -m pytest test_match.py` | Newton |
| Practise | `python practise.py NAME SEED` | `sim/.venv` |
| Fly by her real chip's rules | add `--body share=0.35 rest=5`, or tick the box in the window | `score.py`, `score3d.py`, `practise.py` |
| Let moving air carry her | add `--body carry=1` | `score.py`, `practise.py` |

Run `python flat_path.py` with `sim/.venv` once before `test_match.py`. It makes the three paths that test needs.

Before the first practice, add this simulator to the score book with `sim/python/score_book.py world`. Then plan each idea there first.

## What her best brain scores

New rooms found in a 10 minute trip. A pilot that knows the map finds 1.97.

| | Rooms |
|---|---|
| Fast simulator, still air | 1.69 |
| 3D, still air | 1.68 |
| 3D, air moving at 3 cm/s | 1.06 |
| 3D, air moving at 5 cm/s | 0.54 |

## What it can't tell us yet

- **Her height.** Just 0.1 g too heavy or too light and she leaves her height. With furniture on and air moving at 5 cm/s, 141 of 1,200 trips also went more than 5 cm off her height, mostly after she touched a TV.
- **Moving air.** The 3D one lets air carry her along. The fast one only does with `carry=1`, and then the two fly the same path within 1 cm. How air really moves in a home is still a guess.
- **Her real speed and turning.** We need to film the real Belfy and fit the numbers.
- **Her nodding.** The 3D one shows about 7 times less nodding than our other sums do, so don't use it to say how nodding blurs her sensor.
- **Bumps.** In 3D she bounces off walls a little (9 to 16% of her speed at 6 cm/s). That's a leftover of the engine, not a measured number.
- **Her real chip.** With her chip program as it is and a laptop program that lets her rest after each minute, the same brain finds about 1.07 rooms, not 1.7. Before that fix it was 0.30. Practising with her chip's own rules brings it to about 1.46 in still air, but only 0.37 in 5 cm/s air. Those brains are made for her 0.35 stroke, so practise again if the chip changes.
