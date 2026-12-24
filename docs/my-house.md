# Your house in Belfy's simulator

Belfy should practise in your house before she flies there. You write down your rooms in one text file, and the simulator builds the house from it.

Your house stays on your computer. Keep the file in `sim/my_house/`. Git ignores everything in that folder, and a test checks that it does.

## What to do

1. Draw your home from above on paper: a box for each room, a gap for each door.
2. Measure every room, wall to wall, in centimeters. Write the numbers on the drawing.
3. Measure every door: how wide it is, and how far it is from the corner in both rooms.
4. Measure the big furniture: its size, its height, and how far it is from two walls.
5. Copy `sim/data/my_house_example.txt` to `sim/my_house/home.txt` and put your numbers in.
6. Run `python sim/python/my_house.py sim/my_house/home.txt --copies 200`.
7. Fix any line it complains about, then run it again.

## How to write it

Left, right, top and bottom are the sides of your drawing. It doesn't matter where north is.

| Line | What it says |
|---|---|
| `units: cm` | Your numbers are centimeters. You can also write `units: inches`. This line has to be there. |
| `walls: 11` | Your inside walls are 11 thick. You can measure that in a doorway. |
| `room kitchen: 416 x 308` | The kitchen is 416 from left to right and 308 from top to bottom. |
| `door: kitchen right wall 1, hall left wall 350, wide 83` | This door joins the kitchen and the hall. Its near edge is 1 from the end of the kitchen's right wall and 350 from the end of the hall's left wall. |
| `door: hall bottom wall 33, wide 90` | Only one room, so it leads outside. |
| `window in kitchen: left wall 73, wide 175, up 50, high 240` | A window on the left wall. It starts 50 above the floor and ends at 240. `glass`, `mirror`, `heater` and `vent` work the same way. |
| `sofa in living room: 82 x 181, left 0, top 62, high 71` | The sofa touches the left wall, is 62 from the top wall and is 71 high. |
| `block in bathroom: 168 x 16, right 0, top 0` | A piece of the room that is really wall, like a chimney or a corner that sticks in. |
| `charger in living room: left 374, top 242` | Where the middle of her charger goes. |

- Along a top or bottom wall, count from the left end. Along a left or right wall, count from the top end.
- For furniture, `left 0` is the gap to the left wall. Pick `left` or `right`, and `top` or `bottom`, whichever is closer.
- Add `thick 18` to a door if that wall isn't the usual thickness. Add `up 160` to anything that hangs on a wall.
- Skip small things and pictures. She floats about 125 cm up, so anything lower than 85 cm is only for show.

## What comes out

Two files land in `sim/my_house/`. `home.json` is the house for the 3D view. `home_homes.json` is a list of homes she can fly: yours first, then the copies. In each copy the walls are 3 to 5 cm off, some doors are half open and the chairs have moved, so she learns the house and not the drawing. The simulator rounds walls to 5 cm, so some end up where they were. A half open door can shut her out of a room, just like at home.

The simulator doesn't know yet that her distance sensor can miss glass and mirrors, or that a heater moves the air. It writes down where they are, so we can add that later. To her they are plain walls for now, and there are no people or pets in the house.

## Ways to measure a house

| Way | How far off | Cost | What you get |
|---|---|---|---|
| Tape measure and a sketch (**the easy way**) | The tape is [under 0.3 cm in 10 m](https://uk.rs-online.com/web/content/discovery/ideas-and-advice/tape-measures-guide). With your hands, 1 to 2 cm is my guess. | $0 to $10 (guess) | This text file |
| Laser meter and a sketch (**the exact way**) | [About 0.3 cm in 15 m](https://www.bobvila.com/reviews/best-laser-measures/) | [$20 to $300](https://www.bobvila.com/reviews/best-laser-measures/) | This text file |
| Phone with a depth scanner (iPhone Pro) | The app maker says [1.3 cm](https://poly.cam/blog/polycam-vs-leica-blk360-a-practical-comparison-for-aec-capture). Tests found [about 10 cm between walls](https://isprs-archives.copernicus.org/articles/XLIX-M-1-2026/1/2026/) and [10 to 20 cm](https://mdpi.com/2673-7418/3/4/30). | [Free, or about $25 a month for floor plans](https://poly.cam/pricing) | 3D model, or a floor plan drawing |
| Phone without one | [3 to 5% on average](https://armls.com/how-accurate-are-cubicasa-floorplan-scans), so 12 to 20 cm on a 4 m wall | [Free for a plain one](https://apps.apple.com/us/app/cubicasa-2d-3d-floor-plans/id1439879192) | Floor plan picture |
| Photo of a floor plan | I found no test. It's as good as the numbers printed on it, and it has no furniture. | Free | Numbers to type in here |

A phone scan is quick and shows the right shape, but it's off by more than a tape. Use it to check your sketch.

## What others learned

- **Don't practise in one exact copy.** [Phone2Proc](https://ar5iv.labs.arxiv.org/html/2212.04819) scanned real homes with a phone for about 10 minutes. A robot trained in an exact copy failed when things moved about 1.5 m, because it had learned the spots by heart. Training in many changed copies took success on real robots from 35% to 71%.
- **Practise in the real place's copy.** [EmbodiedSplat](https://arxiv.org/abs/2509.17430) got 20 to 40 points more success after extra training in a phone scan of the place.
- **Things that move still hurt.** [SOUS VIDE](https://arxiv.org/html/2412.16346v2) trained a drone only in scans, with its flying changed a little each time. The real drone managed 5 of 5 flights. With some things taken out of the room it got to the right place in 4 of 5, but faced the wrong way.
