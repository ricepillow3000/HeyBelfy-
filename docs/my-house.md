# Your house in Belfy's simulator

Belfy should practise in your house before she flies there. You write down your rooms in one text file, and the simulator builds the house from it.

Your house stays on your computer. Keep the file in `sim/my_house/`. Before it saves anything, the tool tells git on this PC to skip that folder on every branch. If git could still push it, the tool stops.

## What to do

1. Draw your home from above on paper: a box for each room, a gap for each door.
2. Measure every room, wall to wall, and every door: how wide it is, and how far it is from the corner in both rooms. A tape measure is fine and a laser meter is better. A phone scan was about 10 cm off [in tests](https://isprs-archives.copernicus.org/articles/XLIX-M-1-2026/1/2026/), so don't use one for this.
3. Measure the big furniture: its size, its height, and how far it is from two walls.
4. Copy `sim/data/my_house_example.txt` to `sim/my_house/home.txt` and put your numbers in.
5. Run `python sim/python/my_house.py sim/my_house/home.txt --copies 200`. Fix any line it complains about, then run it again.
6. Open `sim/my_house/home.svg`. Look at this picture, is it your home? Two swapped numbers can still make a house, just not yours.
7. Watch her fly it: `python sim/python/fly_my_house.py sim/my_house/home.txt`. Four simple pilots each get one 10 minute trip in your house and in 19 copies. It prints how many new rooms they find and draws where they flew in `home_flights.svg`.
8. See it in 3D: copy the last line `my_house.py` printed and run it. On a new PC, run `godot --headless --path sim/godot --import` once before that.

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
- Call one room `living room`, because the 3D view looks for it.
- Her balloon is 70 cm wide. The tool warns you about any door that is narrower and names the rooms she can't reach. She never starts in one of those.
- With her flaps she's about 81 cm wide held still and 90 cm flapping. That's worked out, not measured. The simulator doesn't know her flaps can touch a door, so doors under 90 cm are harder at home than in there. The tool names those too.
- The tool stops at a room side over 12 m. If yours really is that long, add `--big-rooms` when you run it.
- Skip small things and pictures. She floats about 125 cm up, so anything lower than 85 cm is only for show.

## What comes out

Three files land in `sim/my_house/`. `home.svg` is the floor plan. `home.json` is the house for the 3D view. `home_homes.json` is a list of homes she can fly: yours first, then the copies. In each copy the walls are 3 to 5 cm off, some doors are half open and the chairs have moved, so she learns the house and not the drawing. The simulator rounds walls to 5 cm, so some end up where they were. A half open door can shut her out of a room, just like at home.

Do one save at a time. Two at the very same moment can mix up the files. If a save gets cut off, you keep the last house or a file is missing, and then you run it again.

The simulator doesn't know yet that her distance sensor can miss glass and mirrors, or that a heater moves the air. To her they are plain walls for now, and there are no people or pets in the house. One wind also blows through all the rooms, right through the walls. It does much of the work, so compare every pilot with the one that never moves.
