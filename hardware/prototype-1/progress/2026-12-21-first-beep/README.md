# Belfy's first beep (night of Dec 21, 2026)

MJ and John soldered for the first time, and Belfy made her first sound.

![The buzzer on the Pico](photos/buzzer-soldered.jpg)

## What works
- The buzzer is soldered straight into the Pico: holes 20 (sound) and 18 (ground).
- The test program loads and runs. MJ heard the chirp. It's quiet on purpose.
- The green light blinks. That's right for now: it means no distance sensor is connected yet.

## Not tested yet
- The distance sensor. It still needs 4 wires.
- The main program, and the laptop reacting to "Hey Belfy".
- How much weight each balloon can lift.

## What's next
1. Test how many grams each balloon lifts, and weigh our parts.
2. Use those numbers to pick the balloons and motors, then order.
3. Solder one distance sensor. A steady green light means it's found. Wave a hand and she chirps.
4. Make the main program's buzzer gentle too, before loading it. We don't know how much power this buzzer pulls. Add a 100 ohm resistor before going louder.

## Which wire goes where

| Part | Pico hole |
|---|---|
| Buzzer sound | 20 |
| Buzzer ground | 18 |
| Sensor SDA | 6 |
| Sensor SCL | 7 |
| Sensor GND | 8 |
| Sensor 3.3V | 36 |

## Pictures
- [Full wiring](diagrams/belfy-first-beep-wiring.png)
- [How to solder](diagrams/how-to-solder.png)
- [Sensor and buzzer](diagrams/sensor-and-buzzer.png)
- [Labels and buzzer](diagrams/labels-and-buzzer.png)
- [Parts we bought](photos/parts-we-bought.jpg)

The pictures show wires on the buzzer. We skipped those and put its legs right into the Pico.

## Try the test program
1. Hold the white BOOTSEL button on the Pico and plug it into a laptop.
2. A drive called RP2350 shows up.
3. Drag `test-program/belfy_gentle_beep.uf2` onto it. Listen for 3 quick chirps.

The code is in `test-program/belfy_first_beep.ino`.
