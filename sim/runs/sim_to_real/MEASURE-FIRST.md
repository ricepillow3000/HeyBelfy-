# Measure first

Belfy has never flown, so the practice wall flights use guesses. This sheet swaps guesses for real numbers. Do one step at a time and fill in the blanks.

**Part A works today.** B, C and D wait for parts. Steps called "PARTS-DAY" are in the new [PARTS-DAY.md](../../../hardware/prototype-1/PARTS-DAY.md), the one that starts with 2 flaps. Its safety rules count here too.

After each part, paste `HARDWARE UPDATE` and your numbers to Claude. Claude puts them where each part says. **(W)** means worked out or guessed, not measured.

## Part A. Today: does she see the wall right?

You need Belfy on her USB cable, a tape measure and a plain wall with no sun on it. No battery, no new parts.

1. Put a small table in front of the wall. The sensor has to sit 70 cm high or more, or she may see the floor (W).
2. Tape the sensor upright on the front of a mug or box, but not over its little black window. Put it at the edge, looking straight at the wall.
3. Clear everything between her and the wall, and 50 cm to each side (W).
4. Plug in her USB cable. Wait for 3 chirps and a steady green light.
5. Take a phone or laptop on the same Wi-Fi and open `http://belfy.local`.
6. Page not found? Open the Serial Monitor at 115200, unplug her, plug her back in, and open the address it prints.
7. Find `tof_ok` on the page. Its first number has to be 1. Is it 0? Unplug her for 5 seconds, plug her back in and look again.
8. Find `forward_mm`. It changes twice a second. Don't press any buttons.
9. Move the table until the tape says 40 cm from the front of the sensor to the wall. Check that the sensor still looks straight at the wall.
10. Step out of her view and count to 5. Check that `tof_ok` still starts with 1.
11. Write down `forward_mm`. Wait 5 seconds and write it again, until you have 3.
12. Do steps 9 to 11 again at 90, 120 and 200 cm.

| Tape says | A perfect sensor says | 1st | 2nd | 3rd |
|---|---|---|---|---|
| 40 cm | 400 | ____ | ____ | ____ |
| 90 cm | 900 | ____ | ____ | ____ |
| 120 cm | 1200 | ____ | ____ | ____ |
| 200 cm | 2000 | ____ | ____ | ____ |

If `tof_ok` starts with 1, `9999` means she sees nothing and `0` means a bad reading. Write those down too, they count. If it starts with 0, the number is old or fake, so don't write it down.

**What it replaces**

- How much the 3 readings jump around: a first look at `sensor_noise_m`. Three readings make a rough number.
- Any `9999` or `0`: a hint for `sensor_dropout`. Twelve readings are too few to replace it.
- How far off she is from the tape: `body.json` has no name for this yet. Tell Claude anyway. The 90 cm row matters most, because the new program turns her back at 90 cm.

## Part B. When the parts come: weight, then lift

**Weigh every part** on the small scale. This is PARTS-DAY steps 14 to 20. Weigh only what flies: 2 motors, 2 flaps, one sensor.

| Weigh | Grams | Replaces |
|---|---|---|
| Battery | ____ | `part_battery_g` |
| 2 motors and their cards | ____ | `part_flap_motors_g` |
| Booster | ____ | `part_booster_g` |
| Switch, capacitor, diode, 2 resistors | ____ | `part_switch_capacitor_resistors_g` |
| 2 flaps | ____ | `part_flaps_g` |
| All wires and the plug cable | ____ | `part_wire_g` |
| Tape: the roll before, minus the roll after. Fill this in after PARTS-DAY step 76 | ____ | `part_tape_g` |
| Pico, buzzer and front sensor | 6.8, done | `part_pico_buzzer_sensor1_g` |

Sensor 2 and the turn sensor stay off, so tell Claude they're 0 for now.

**Then the lift.** Use the bare balloon, with no parts on it.

1. Measure the flat, empty balloon across: ____ inches. That's `balloon_diameter_in`.
2. Have it filled, then wait 1 hour indoors.
3. Turn off the heat, AC and fans.
4. Tie a string to a heavy mug.
5. Put the mug and all of the string on the kitchen scale. Write it down: ____ g.
6. Tie the string's free end to the balloon.
7. Let the balloon float straight above the mug, touching nothing. Mug lifts off? Use a heavier one and start at step 4.
8. Wait until it's still. Write down the scale: ____ g.
9. Take the second number away from the first. That's her lift: ____ g.
10. Do steps 5 to 9 two more times: ____ g and ____ g.

**What it replaces:** the middle one is `lift_g`. The lowest and highest are `lift_range_g`. If you also do the paper cup in PARTS-DAY steps 25 and 26, use the cup's number for `lift_g`, because the small scale is finer. Then read PARTS-DAY step 27 to see if it's enough.

## Part C. First flaps: do they push back too?

Soft flaps can fold. Then "back" still pushes her ahead, into the wall. Check this on a stick after PARTS-DAY step 71, before you tape anything on the balloon.

1. Switch OFF and unplug the battery.
2. Tape one motor on each end of a light wood or plastic stick, 80 cm apart, shafts DOWN, both facing the same way as on her.
3. Tape the Pico, battery and booster in the middle, with the front sensor looking away from the stick.
4. Pull the right flap off.
5. Hang the stick by its middle on 1.5 m or more of sewing thread. Keep 1 m clear all around.
6. Tape a coin or clay on the right end until the stick hangs level.
7. Plug in the battery, switch ON and step back. Stay quiet, because loud sounds make the flaps move.
8. Wait for 3 chirps and a steady green light. Start the Belfy window.
9. Let the stick hang for 5 minutes. Then watch it for 50 seconds with no key held. Does it turn by itself? Wait longer and watch again. Write down what it does in the end.
10. When the stick is still, hold `w`. Time an eighth of a turn, which is half of a square corner. Let go after 50 seconds even if it isn't there yet.
11. Write down the seconds and which way it turned, seen from above. Not there at 50 seconds? Write "not there".
12. Switch OFF, steady the stick, and wait 30 seconds.
13. Switch ON and wait for the 3 chirps. When the stick is still, hold `s`. Time an eighth of a turn again, and write down which way it turned.
14. Do steps 10 to 13 until you have 3 of each. Switch OFF between them.
15. Switch OFF and unplug the battery. Take the coin off. Put the right flap back on with parts 8 and 9 of PARTS-DAY step 62. Then go to PARTS-DAY step 72.

An eighth of a turn takes about 30 seconds with `w`, and up to about 40 with `s` if back is weak (W).

| | 1st | 2nd | 3rd | Which way |
|---|---|---|---|---|
| No key, 50 seconds | ____ | | | ____ |
| `w`, ahead | ____ s | ____ s | ____ s | ____ |
| `s`, back | ____ s | ____ s | ____ s | ____ |

**`s` has to turn the stick the opposite way from `w`.** Do both turn it the same way? The flap folds. Don't fly with it. Make it stiffer and test again.

**What it replaces:** `BACK_SHARE` in `wall_rehearsal.py`, the guess that back pushes 0.6 to 1.0 times as hard as ahead. Slower going back means a smaller number. Give Claude all 6 times and the no key row. This is one flap on a stick, so it's a rough answer.

## Part D. The tape test with 2 flaps

Do it when she floats, after PARTS-DAY step 87. You need 2 people and a phone.

- **Thread person:** holds the sewing thread loose the whole time, holds Belfy, and lets go of her.
- **Laptop person:** starts the timer, holds the key and says "now" at 30 seconds.
- **Phone:** films from a stand, with the X, the floor and Belfy in the picture.

1. Shut the doors. Turn off the heat, AC and fans.
2. Clear 2.5 m in front of her and 2 m behind her.
3. Tape an X on the floor.
4. Hold her still above the X, as high as the thread holder can reach.
5. **Flaps off:** start filming. Let go and start a 30 second timer at the same moment. Say "now" at 30 seconds.
6. Stop the video at "now" and find the floor under her middle. Mark that spot.
7. **Ahead:** same spot, same way, but hold `w` for the 30 seconds. Mark it from the video.
8. **Back:** same spot, same way, but hold `s` for the 30 seconds. Mark it from the video.
9. Measure from the X to each mark. In front of the X is plus, behind it is minus.
10. Do steps 4 to 9 two more times.

She landed, or the thread went tight? Do that one again.

| | 1st | 2nd | 3rd | Middle one |
|---|---|---|---|---|
| Flaps off | ____ cm | ____ cm | ____ cm | ____ cm |
| Ahead, `w` | ____ cm | ____ cm | ____ cm | ____ cm |
| Back, `s` | ____ cm | ____ cm | ____ cm | ____ cm |

- **Push** = ahead minus flaps off: ____ cm
- **Brakes** = flaps off minus back: ____ cm

**There's no pass number yet.** The old ones were for 4 flaps, so don't use them here. Write down what happens. One thing is still a stop: if "back" doesn't take her further back than flaps off, tell Claude before you go near a wall.

**What it replaces:** Claude uses Push to work out `PUSH_MN` in `wall_rehearsal.py`, the one the practice wall flights use, and `thrust_m_s2` and `thrust_range_m_s2` in `body.json`. Say "2 flaps at power 0.6", because today's numbers are for 4 flaps at full power. It's a rough answer, since her drag is still a guess. This test doesn't measure `drag_per_m`, `top_speed_m_s` or `turn_rate_rad_s`, so those stay guesses.

## Which part helps the wall flights?

| Part | Helps with |
|---|---|
| A | Where she really turns back |
| B | If she floats at all. The practice flights are flat, so they don't use weight |
| C | If she can back up |
| D | How fast she goes and how well she brakes |
