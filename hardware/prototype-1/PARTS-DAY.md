# Parts day: from the box to her first flight

Go in order. Each step says what to do, what you should see, and what to do if you don't. [wiring.md](wiring.md) shows every wire.

**Also get:** tiny slide switch, 220 uF capacitor, two 100k resistors, Schottky diode, flap film and rods, index cards, multimeter, 25 to 40 g of clay, light string.

**Stay safe**

- Charge only with the Adafruit charger, on bare tile, and stay with it. Don't solder its 500 mA jumper. This battery takes 400 mA at most.
- Puffy, dented, hot or smelly battery? Unplug it, take it outside and don't use it again.
- Unplug the battery itself before you solder or plug in USB. Switch OFF isn't enough.
- Never fly over people or pets, or near vents, fans, heaters or candles.

**Write a number down.** In `sim/runs/real_body/body.json`, find the name from the step. Change `value`, set `status` to `"MEASURED"` and put your name and the date in `source`. Weights go in twice, like `[8.3, 8.3]`. Or paste `HARDWARE UPDATE` and the number to Claude.

**The ready check** only reads, so her flaps never move. Run it from the main folder. `ADDRESS` is [what she prints when she starts](progress/2026-12-22-hey-belfy/README.md#try-it-again).

```
sim/.venv/Scripts/python.exe sim/runs/real_body/ready.py --ip ADDRESS
```

## 1. Cut and weigh

1. **Cut the plugs off 4 motors.** Each has an orange, a red and a brown wire. Other colors? Stop and look that motor up.
2. **Make 4 [flaps with horns](shopping-list.md#the-flaps) and 4 motor cards.** A flap is 1 g or less.
3. **Cut the battery cable.** Keep a short piece with the end your battery plugs into. Its 2 bare wires must never touch.
4. **Cut every wire to reach its spot in part 7.**

Now weigh. The grams are GUESSes, so write what your scale says. Step 17 checks the total.

| # | Weigh | About | Write it in |
|---|---|---|---|
| 5 | The battery | 8.2 g | `part_battery_g` |
| 6 | 4 motors and their cards | 20 to 22 g | `part_flap_motors_g` |
| 7 | The booster | 1 g | `part_booster_g` |
| 8 | Switch, capacitor, diode and 2 resistors | 1.3 to 2 g | `part_switch_capacitor_resistors_g` |
| 9 | 4 flaps with their horns | 3 to 4 g | `part_flaps_g` |
| 10 | All the wires and the cable piece | 8 to 11 g | `part_wire_g` |
| 11 | The whole tape roll | any | On paper, for step 43 |

`part_pico_buzzer_sensor1_g` and `part_sensor2_g` are done. The turn sensor stays off, so `part_turn_sensor_g` is `[0, 0]`.

12. **Put the battery on its charger.** Red light, then green when it's full. No light? Push the plug in all the way.

## 2. Lift test

13. **Measure the empty balloon across.** 36 inches goes in `balloon_diameter_in`. Set `balloon_count` to 1 too.
14. **Have a store fill it, then wait 1 hour.** Ask for helium as close to 100 percent as they have, 95 at least. No throwaway tanks. It's firm and pulls up.
15. **Hang a cup under its middle and add coins** ([picture](progress/2026-12-22-sensor-and-balloons/diagrams/balloon-weight-test.png)). It hovers for 10 seconds, fans off. If it rises, add a coin. If it sinks, take one out.
16. **Weigh the cup, coins, string and tape together.** 66 to 73 g (GUESS) goes in `lift_g`, just one number. Under 60? The helium is weak.
17. **Run the ready check without `--ip ADDRESS`.** It says "She floats". The other `NO-GO` lines can wait. If she's too heavy, cut parts in [this order](parts-and-weight.md#if-its-too-heavy-cut-in-this-order).

## 3. Solder, battery and USB unplugged

A good joint is shiny and holds a soft tug. If not, heat it again with a little solder. No motors yet.

| # | Solder this | To |
|---|---|---|
| 18 | Sensor 1's SHUT | Hole 9 |
| 19 | Sensor 2's SDA, SCL, SHUT and 3V3 | Holes 6, 7, 10 and 36. Never 39 or 40, they're too strong. |
| 20 | The cable's plus wire | The switch's middle leg |
| 21 | The diode's striped end. Twist its plain end with the switch's end leg, booster IN and a leg of resistor A | Hole 39 |
| 22 | The cable's minus wire, booster GND, sensor 2's GND and a leg of resistor B, twisted together | Hole 38 |
| 23 | The free legs of resistors A and B, twisted together | Hole 31 |
| 24 | The capacitor. Backward, it can pop. | Long leg to booster OUT, striped leg to booster GND |

25. **Cover every joint and the back of every board with heat shrink or Kapton tape.** No bare metal on the foil.

## 4. Check before power

26. **Set the meter to beep. Touch holes 39 and 38, then 36 and 38.** No steady beep, a short blip is fine. If it keeps beeping, two joints touch. Find them first.
27. **Touch the switch's two used legs.** It beeps when ON and is quiet when OFF. If not, redo the switch. **Leave it OFF.**
28. **Plug in the battery with the switch still OFF.** Nothing happens. If anything gets warm, unplug.
29. **Set the meter to DC volts. Touch red to the switch's middle leg and black to hole 38.** 3.7 to 4.2 V goes in `battery_v`. **A minus sign means plus and minus are swapped.** Unplug and swap the 2 wires.
30. **Turn the switch ON.** A steady green light and 3 chirps in about 15 seconds. No light means no Wi-Fi. If she's hot, smelly or silent, switch OFF, unplug and go back to 26.
31. **Measure booster OUT and GND.** About 5.2 V. If not, switch OFF. No motors until this is right.

## 5. Motors, one at a time

Keep 1 m clear in front of both sensors. Closer than 90 cm she slows down, and closer than 45 cm she backs away by herself. Loud sounds make her wiggle, so keep your fingers out.

32. **Unplug, then solder the front left motor:** orange to hole 14, red to booster OUT, brown to booster GND. Red and brown run side by side, as short as they can be. Long thin ones starve her.
33. **Tape the motor to a box, shaft DOWN.** Mark which way her nose points.
34. **Plug in and switch ON.** The shaft jumps to its middle and stops. If it's hot or keeps buzzing, switch OFF.
35. **Push the flap on, pointing straight out.** If it's crooked, pull it off and turn it a notch.
36. **Start [belfy_remote.py](laptop/belfy_remote.py) with `--ip ADDRESS`.** Her numbers show up. If not, check that the laptop is on her Wi-Fi.
37. **Hold `w` for 3 seconds, then let go.** A fast swing toward her back, a slow one forward, and she stops in about 1 second. If it's the wrong way, flip its sign in [`SERVO_DIR`](README.md#bench-test-balloon-off).
38. **Do 32 to 37 for front right (hole 15), back left (16) and back right (17).** Get each one right before you add the next.
39. **Open `http://ADDRESS` and hold `w` for 10 seconds with all 4.** `uptime_s` keeps growing. If it jumps back to 0, the motors starve her, so shorten red and brown. Set `flap_motors_present` to `true`.

## 6. Sensors

40. **Hold a hand 30 cm from sensor 1.** `front` drops to about 300. Stuck at 9999? Check SHUT in hole 9, then switch OFF and ON.
41. **Hold a hand 30 cm from sensor 2.** `angled` drops to about 300. Stuck at 9999? Check SHUT in hole 10, then switch OFF and ON. Set `left_present` to `true`.

## 7. Tape and balance

Draw a ring 5 cm under the seam. Measure along it from her nose, to her left or right (GUESS, from [MJ's drawing](progress/2026-12-22-sensor-and-balloons/diagrams/belfy-body-layout.png)):

| Pico, sensor 1 | Sensor 2 | Switch, capacitor | Front motors | Back motors | Booster | Battery |
|---|---|---|---|---|---|---|
| 0 cm | 16.7 cm left | 16.7 cm right | 30 cm each side | 77 cm each side | 91 cm right | 107 cm, her back |

42. **Unplug the battery, then tape each part on its spot, motors on their cards, shafts DOWN.** Leave a small wire loop at each motor. Set `sensor2_left_deg` to 28. If sensor 2 isn't at 16.7 cm, its degrees are cm x 1.68. Never past 18 cm, or her flap gets in its way.
43. **Weigh the tape roll again.** What's gone, 2 to 4 g, goes in `part_tape_g`.
44. **Run the ready check.** It says how much clay and where. Today's GUESS is 5 to 21 g, 1.5 to 10 cm behind her belly middle.
45. **Hold her and press the clay on.** She's level. With no clay her nose tips down 8 to 10 degrees (GUESS). If she tips, slide the clay toward the high side.
46. **Let go for 10 seconds, fans off.** She hovers or sinks very slowly. If she rises, add a crumb. If she sinks fast, take one off. Set `balloons_present` to `true`.

## 8. First float, on a string

47. **Turn off the AC, heat and fans, and shut the doors.** Still air, and nobody in the room but you.
48. **Tape 2 m of string next to the clay and hold the other end.** She still hovers. If she sinks, take off a crumb.
49. **Plug in, switch ON and run the ready check.** It says `GO`. If not, fix each `NO-GO` line.
50. **Hold `w` for 2 seconds.** Nose first, and the flaps stop when you let go. If she backs up or spins, go back to 37.
51. **Hold `w` toward a wall.** She backs away by 45 cm. A soft bump is OK. If she keeps pushing, go back to 40.

## 9. First free flight

52. **Take the string off and add clay until she hovers again.** Never let go if she rises.
53. **Film it. Fly with `w`, `a` and `d` for 1 minute.** Slow glides and turns. If anything looks wrong, press space to STOP. She can't see behind her.
54. **Press space, catch her, switch OFF and unplug.** No lights.

Her speed and turning stay a GUESS until you [measure that film](README.md#flight-day).
