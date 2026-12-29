---
name: belfy-home-look
description: Makes pictures and films of Belfy's simulator homes look warm and real, using 12 look words. Use when rendering Belfy in a home, painting a new furniture model, or fixing a picture that looks cheap or flat.
---

# Belfy's home look

Use this for any picture or film of Belfy inside a home from her simulator. It paints and lights the real saved house. It never moves, adds or resizes a thing she can bump.

## The one command

```
blender -b --factory-startup --python-exit-code 1 -P sim/blender/film.py -- --trip TRIP.json --results RESULTS.txt --out DIR --look home --frames 60,900 --samples 64 --percent 50 < /dev/null
```

The camera stands still inside the room, at her height (1.25 m), for 3 to 6 seconds a shot. For one shot of the whole home from above, add `--view above`.

`--without "water caustics"` takes one word out, so you can see what it does. For a final picture use `--samples 256 --percent 100`.

## The 12 words

All of them live in `sim/blender/nice_look.py`. The numbers are the ones that worked.

| Word | What you see | Knob |
| --- | --- | --- |
| procedural noise | wood grain, cloth folds, plaster, grass | grain mix 0.5 on furniture, 0.6 on floors |
| normal mapping | floor grooves, tile grout, rug weave | groove 8 mm on boards, 15 mm on tiles, thread 30 mm on rugs |
| roughness map | wet tile next to dry tile, worn boards | wet 0.03, dry tile 0.55, boards 0.22 to 0.60 |
| ambient occlusion | darker shelf insides and corners | mix 0.6 to 0.8 on furniture and 0.2 on walls, reach 0.25 to 0.5 m |
| soft directional shadows | chairs and stools stand on the floor | sun power 12 inside, 4 from above where no roof stops it, softness 2.5 degrees |
| subsurface scattering | lamp shades, leaves and curtains glow | weight 1, Thin Wall on |
| planar reflection | the standing mirror and the TV front | roughness 0.01 |
| water caustics | dancing light lines by a fish tank | lamp power 90. The lines are painted into the tank's lamp, not worked out from real waves |
| fresnel rim light | a bright edge on Belfy and on glass | two lamps that shine only on her, 70 and 60 |
| volumetric fog | far things look softer | thickness 0.014 |
| emissive bloom | a glow around bulbs and the TV | strength 1.1, only above brightness 2 |
| ACES filmic tone mapping | soft bright spots, film-like color | view ACES 2.0, exposure 0.9 inside, 0.5 from above |

## Painting a new model

Give its materials these names and the look does the rest. An ending like `.001` is fine.

`glass, water, shade, bulb, screen, metal, fabric, leaf, tile, wood_oak, wood_walnut, ceramic_white, painted_white, mirror`

- Never put `glass` in the name of something solid. Godot makes everything called glass see-through.
- `rug`, `blanket` and `curtain` work too. Any other name keeps its own color and gets a little grain.
- A lamp only gives light when its piece name ends in `lamp` and it has a `bulb` or `shade`.
- A room with a toilet, bathtub or shower gets wet tiles. Every other room gets wood boards.
- To add a name, add one line to `STYLE`.

## Never do this

- Never add furniture, plants or people the simulator doesn't have. Plain light ground and a clear sky outside are the only extras.
- Never move, stretch or hide a thing to get a nicer picture.
- Never speed up a film without saying so in the caption.
- Never hide help she had. The one small line at the bottom names the brain and the senses that flew the trip, and tells the true time of its own picture. The rest, like what the simulator told her, goes in the proof card `film.py` writes next to the pictures. Keep that card with any picture you copy.
- Never call the fish tank lines real water physics.

## How to check it

1. Run `python -m pytest sim/blender/tests/test_nice_look.py < /dev/null`. It takes about a minute and a half. It checks that nothing moved and that each word still shows.
2. Open every picture and look. Belfy should be the first thing you see.
3. For an on and off pair of every word: `blender -b --factory-startup --python-exit-code 1 -P sim/blender/tests/nice_look_probe.py -- OUT_DIR 50 128 < /dev/null`. Models that aren't in the repo yet show up there as plain boxes.
