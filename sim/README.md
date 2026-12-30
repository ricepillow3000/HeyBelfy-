**The way we simulate Belfy now is in [`flight/`](flight/README.md): fast practice on the graphics card, then full 3D in Newton. Below is her first room, where it all started.**

# Belfy's first room (HB-5)

Belfy is a floating baby seal. Here she lives in a plain empty room and learns the very first
skills of Level 1: move, turn, stop, stay away from walls, and reach the nest (the green circle).

She learns by trying things and getting points (this is called reinforcement learning):
- +10 points for landing softly on the nest (close and slow)
- a few small points for getting closer to the nest
- -1 point for bumping a wall or a box
- a tiny cost for every step, so she does not waste time

## What is in here

| Folder or file | What it is |
|---|---|
| `python/belfy_env.py` | The practice room as code. It has the floating rules (push, glide, slow down) and the points. |
| `python/train.py` | Lets Belfy practice. Saves her brain to `models/belfy_ppo.zip`. |
| `python/evaluate.py` | A test: 100 tries with random moves, then 100 tries with her trained brain. Also draws a picture of her paths. |
| `python/tests/test_env.py` | Checks that the room follows its rules (walls, boxes, feelers, speed limit, drag, same seed gives same run). |
| `godot/` | The same room in 3D, in the Godot game engine. You can fly Belfy yourself with the keyboard. |

Level 2 (HB-58) puts 3 solid boxes in the room, and the nest is always easy to reach.
Belfy gets 8 feelers, like whiskers, that tell her how far the nearest wall or box is in each direction.

Safety rule: the speed limit (0.3 meters per second) and the walls are plain code in the room
(`belfy_env.py` and `belfy.gd`). The learned brain can never switch them off.

## Run the learning part (Windows or Mac)

Install Python 3.10 or newer first. Then, in a terminal inside the `sim/python` folder:

```
python -m venv ../.venv
```
- Mac: `source ../.venv/bin/activate`
- Windows: `..\.venv\Scripts\activate`

```
pip install -r requirements.txt
python -m pytest        # the room's rule checks, all should pass
python train.py         # practice, about a minute on a laptop
python evaluate.py      # random vs trained, prints the scores
```

`requirements.txt` has the exact versions we used. `torch` there is the normal build; if you
want the small CPU-only one, install it first with
`pip install torch --index-url https://download.pytorch.org/whl/cpu`.

`evaluate.py` saves its path picture to `sim/runs/sim-paths.png`.

## Run the Godot room

1. Download Godot 4.7 (the normal one, not .NET; we use 4.7.2) from https://godotengine.org/download
2. Open Godot, press Import, pick `sim/godot/project.godot`, then press the Play button.
   It opens a real apartment, with her nest, its walls and its furniture. For the old plain room, start Godot with `--room=4x4`.
3. Belfy drives herself now and follows her mood. Hold W / A / S / D (or the arrows) to fly her
   yourself; let go and she goes back to her mood. R moves her nest. The person in the living room is you.
   Mood keys (HB-24, keys stand in for your face until the webcam step):
   - H = say hi (her pout goes down)
   - 1 = you look focused (she floats by your desk), 2 = tired (she nudges you), 3 = frustrated (she hugs you)
   - 0 = done studying (happy wiggle)
   - T = pretend a day went by without a hello (her pout goes up 12)
   Her mood is saved in a small file on your computer only.
4. Change the plain room's size: open `main.tscn`, click **Main** in the Scene panel, then drag **Room Size** in the Inspector.
   The floor, walls and nest all follow. The camera stays close to her, and a blue arrow points to her nest. Her brain learned in a 4 m room, so 4 is the default there.

Press **B** to let her trained brain fly her (HUD says brain: on). It learned in a small plain room, so in the apartment she often gets lost (she landed in 6 of 20 tries), and the screen says so. Hold W / A / S / D and you take over; let go and the brain flies again.
The brain comes from `python export_brain.py` in `sim/python`: run it after `train.py`, then run `make_fixtures.py` and commit both files in `sim/godot`.

Belfy in Godot uses the same numbers as the Python room, so she glides the same way.
If you change a number in one place, change it in the other too.

## Run Godot from the command line (my PC, HB-47)

Where Godot lives on a computer goes in `sim/godot/.godot-path` (one line, never committed).
From the repo folder in PowerShell:

```
$g = Get-Content sim/godot/.godot-path
& $g --headless --path sim/godot --import                       # once on a fresh copy, so Godot learns the class names (BelfySave and friends)
& $g --headless --path sim/godot -s res://tests/test_mood.gd   # Belfy's mood and save checks, prints PASS or FAIL
& $g --headless --path sim/godot -s res://tests/test_obs.gd    # Level 2: feelers and boxes match Python, prints ALL PASS or FAIL
& $g --headless --path sim/godot -s res://tests/test_brain.gd  # her brain picks the same moves as Python, prints ALL PASS or FAIL
& $g --headless --path sim/godot -s res://tests/test_person.gd # the person from make_person.py loads, adult sized, standing and sitting, happy, sad and calm in 2 looks, prints ALL PASS or FAIL
& $g --headless --path sim/godot -s res://tests/test_rules.gd  # rules from old bugs, each tried on many random rooms, spots and models
& $g --headless --path sim/godot -s res://tests/test_home.gd   # it opens the real apartment, and she stays big and in view there and in a saved flight
& $g --headless --path sim/godot -s res://tests/test_view.gd   # the camera floats near her face, nothing hides her, and it never jumps
& $g --headless --path sim/godot -s res://tests/test_rules_trips.gd   # every kind of old and new saved trip opens
& $g --headless --path sim/godot -s res://tests/test_rules_starts.gd  # a test that crashes, or a demo nobody made, always exits 1
& $g --path sim/godot -- --demo=hug                             # a robot presses keys and saves sim/runs/hug_1.png
```

Demos: `cheerful`, `boxes` (the Level 2 room), `tsundere4`, `tsundere5`, `nudge`, `hug`, `takeover` (hold W during a hug, then let go), `brain` (her brain flies her to the nest from 5 starts and prints the steps each took).
They count frames instead of using a clock, use their own save file (yours is never touched), and only
run when you add `--demo=`. They play in the plain room. Add new ones in `godot/demo.gd`.

Replay: `--replay=FILE.json` builds a house from a saved Python trip (its walls, furniture and nest) and moves Belfy along the exact path the Python brain flew, leaving blue dots behind her. Add `--quit-at-end` to stop when she is done. A flight in a real apartment gets the camera that floats near her face: V looks from above, L shows her sight lines. Make the file from a fly log with `python export_replay.py --log LOG.json --out trip.json` in `sim/python`: then the house gets wood floors, painted walls (low on the camera side, no ceiling), the real furniture models and a glowing charger pad on the nest. It is a replay, so the brain thinks in Python, not in Godot. Check: `& $g --headless --path sim/godot -s res://tests/test_replay.gd`.

Real parts replay: `& $g --path sim/godot -- --replay=C:/path/to/repo/sim/runs/real_body/parts_trip.json` flies her true-size parts through a furnished home at real speed. Her flaps move with the power she used, and two thin beams show what her two distance sensors read: red under 0.45 m, amber under 0.9 m, no beam when they see nothing. Walls on the camera side are drawn low, but she feels them at full height. Add `--from=520` to start 52 seconds in, or `--every=5` to play 5 times faster. `python trip.py --seed 10200 --out C:/path/new_trip.json` in `sim/runs/real_body` flies a new trip and says in words what she did. Checks: `python -m pytest test_trip.py` there, and `& $g --headless --path sim/godot -s res://tests/test_parts_trip.gd`.

Film: `sim/blender/film.py` turns the same trip file into a Blender film, with the house, the people and Belfy exactly where they were saved. It films from her own height inside the rooms, or from above with `--view above`. One small line on the picture says it's the simulator, which brain and senses flew it, the time in the trip and any speed-up. If the trip isn't saved in git just as it is, the line says that too. A proof card next to the pictures says the rest, like which house it is and what help the simulator gave her. The commands are at the top of the file. Check any trip before you film it: `python sim/blender/tests/film_check.py TRIP.json --results RESULTS.txt`.

The Level 2 boxes and the numbers she senses (21 a look, or 31 with the v2 senses) are checked against Python with `sim/godot/fixtures/obs_cases.json`.
Change the Python room, then run `python make_fixtures.py` in `sim/python` and commit the new file (a Python test fails if it is stale).

`gate.py` is Belfy's exam: `python gate.py dodge_boxes` trains her on 3 seeds, then grades each brain on 100 rooms she never saw.
A lesson passes only if every seed beats its gate (how often she lands, how few bumps, how few steps); the gates live in `lessons.py`.
The step gates count raw steps. She is slower now (0.3 meters per second, and 0.6 meters wide).
A test pilot that only flies straight at the nest (not a trained brain) tried the 200 validation rooms (seeds 2000 to 2199) at her new size.
Its average steps, for every trip (and for the trips that landed), against the gate:
- find_bed: 67.6 (61.5) of 80
- dodge_boxes: 79.0 (63.9) of 100
- gentle_flying: 79.0 (63.9) of 120
- many_rooms: 106.2 (60.8) of 120
It prints a table and PASS or FAIL, adds one line per seed to `sim/runs/exams.jsonl`, and logs to TensorBoard (`tensorboard --logdir sim/runs/tb`).

## What is next

- Level 2: add obstacles (boxes) to the room, so she learns to go around things.
- Later: connect Godot to Python with Godot RL Agents, so the trained brain flies the 3D Belfy.
