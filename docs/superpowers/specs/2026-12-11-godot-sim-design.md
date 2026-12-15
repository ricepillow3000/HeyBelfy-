# Belfy's full simulation in Godot (design, 11 Dec 2026)

## Why
I want Belfy's trained brain flying her in the 3D Godot room, around furniture, in a cute body,
so I can see her learn and record clips and stills for the waitlist gallery. Training stays in
Python because it is fast (300,000 tries in under a minute). Godot is for seeing and showing.

## Goals
- Godot's room matches Python's Level 2 room: same boxes, same 8 feelers, same 21 numbers she senses.
- Her trained Python brain flies her in Godot by itself. WASD still takes over, like now.
- A first-draft Blender body (I polish it later) replaces the primitive seal.
- One command records a gallery clip (MP4 and WebM) and stills.

## Non-goals
- Training inside Godot (that is Godot RL Agents, later).
- Putting the clips on the live site (needs my OK, separate ticket).
- A final, polished Belfy model.

## Anti-goals (a failure even if it works)
- Godot and Python quietly seeing different numbers, so the brain acts wrong in 3D.
- Safety rules (speed cap, solid walls and boxes) living in the brain instead of plain code.
- Anything that looks scary or robotic. She stays soft, round, white, cozy.

## Approaches for brain to Godot
| | How | Trade-off |
|---|---|---|
| **A (picked)** | Export the brain's weights to `brain.json`; GDScript does the small math (21 in, 64, 64, 5 out, tanh) | No new installs, runs on the website too. Watch-only, no training in Godot |
| B | Godot RL Agents socket to Python | Can train in Godot later, but needs Python running, can't go on the site |
| C | ONNX in Godot | Needs the .NET Godot build, a reinstall |

I picked A on 11 Dec 2026. B comes later for training.

## Tickets, in order
1. **HB-59 Godot Level 2 room:** boxes plus 8 feelers in GDScript, same math as `belfy_env.py`.
   Check: Python writes test states plus the 21 numbers it expects to a fixture file; a headless
   Godot test reads it and must match each number within 0.0001.
2. **HB-60 Brain in Godot:** `export_brain.py` writes `sim/godot/brain/belfy_brain.json`;
   `belfy_brain.gd` runs it. Check: Godot picks the same move as Python on every fixture state.
   Key B switches between "brain flies to the nest" and her mood mode (my call).
3. **HB-61 Draft body:** `sim/blender/make_belfy.py` builds her with the portable Blender
   (round white body, 2 fins as their own objects, eyes, pink cheeks, glossy) and exports
   `belfy.glb`. Godot uses it; the fins still wiggle. Check: headless Blender makes the file with
   Body, FinL, FinR; a Godot test finds the fins.
4. **HB-62 Gallery recording:** a `--demo=brain` run with Godot's built-in movie writer (fixed
   frame rate, so the same every time), and FFmpeg makes MP4, WebM and a few PNG stills in
   `sim/runs/gallery/`. Check: the files exist with the right size and length.

## Roadmap
This moves "brain in Godot" (Feb) and "Blender body" (21 Dec) earlier. I said go on 11 Dec 2026.
HB-59 updates `docs/roadmap.md` to match.

## Left to the builder
File layout inside `sim/godot`, lighting, camera angles, clip length (aim for 10 to 20 seconds).
