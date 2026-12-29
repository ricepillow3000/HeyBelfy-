# Prototype 1 wiring (Pico 2 W body, brain on the laptop)

Belfy's body carries only a tiny Wi-Fi controller (Raspberry Pi Pico 2 W), 4 flap motors, 2 distance sensors, a buzzer and a battery. The laptop does the thinking and the listening.

Pin numbers below are the Pico's **printed pin numbers** (1 to 40, counting down the left side from the USB plug, then up the right side). The "GP" names are what the code uses.

## Pin by pin

| Pico pin | Name | Goes to |
|---|---|---|
| 14 | GP10 | Front left motor, signal (orange wire) |
| 15 | GP11 | Front right motor, signal |
| 16 | GP12 | Rear left motor, signal |
| 17 | GP13 | Rear right motor, signal |
| 6 | GP4 | SDA on both distance sensors |
| 7 | GP5 | SCL on both distance sensors |
| 9 | GP6 | SHUT (or XSHUT) on the **forward** distance sensor |
| 10 | GP7 | SHUT (or XSHUT) on the **angled** distance sensor |
| 20 | GP15 | Buzzer, one leg. The other leg goes in pin 18 (GND). Add a 100 ohm resistor before making her louder |
| 31 | GP26 | Battery check, optional (middle of the two 100k resistors) |
| 36 | 3V3 OUT | 3V3 on both distance sensors. Never 5 V: it can damage them |
| 39 | VSYS | Battery +, after the switch and the small diode |
| 38 | GND | Every ground (battery -, booster GND, motor brown wires, sensors, buzzer) |

**Motor wires (FEETECH FS0307): orange** is signal, **red** is 5 V, **brown** is ground. You can see them in [Pololu's photo](https://www.pololu.com/product/3420). Other colors? Stop and look that motor up.

The angled sensor points to the left by default. If you tape it pointing right, change `TOF_ANGLED_SIDE` to `+1` in the code.

## Power

```
Battery + --- switch --+--> diode, stripe toward the Pico --> Pico pin 39 (VSYS)
                       |
                       +--> MiniBoost IN --> 5 V OUT --> red wire of all 4 motors
                                                    \--> 220 uF capacitor to GND (+ leg to 5 V)
Battery - ------------------> GND (Pico pin 38, booster GND, motors' brown wires, sensors)
```

Rules:

- **Unplug the battery itself before you plug in USB. Switch OFF isn't enough.** The Pico sends USB power out of pin 39 ([its datasheet](https://pip.raspberrypi.com/documents/RP-008304-DS-pico-2-w-datasheet.pdf), section 3.5). Pin 39 shares a wire with the booster, so without the diode the flaps can move with the switch OFF. The diode blocks that path and still lets the battery feed the Pico. We worked this out from the datasheet and haven't tried it on the bench.
- **Don't solder the charger's 500 mA jumper.** [The battery](https://www.adafruit.com/product/3898) takes 400 mA at most. [The charger](https://www.adafruit.com/product/4410) starts at 100 mA, so a full charge takes 4 hours or more.
- **Capacitors have a + and a - leg.** The longer leg (and the side without the stripe) is +. Backwards, they can pop.

Battery check (optional): two 100k resistors in a chain from battery +, after the switch and before the diode, to GND. The middle joint goes to pin 31. The code stops flapping below 3.45 V. Without it, use a phone timer.

## Distance sensors (SparkFun VL53L1X from Micro Center)

Each board has pins marked GND, 3V3, SDA, SCL, INT and SHUT. Use 5 of them:

- GND to GND, 3V3 to Pico pin 36
- SDA to pin 6, SCL to pin 7 (both sensors share these)
- SHUT to pin 9 (forward sensor) or pin 10 (angled sensor)
- Leave INT empty

Solder both SHUT wires, on pin 9 and pin 10, before you power up two sensors. In our test with pretend sensors, no SHUT wires means both sensors answer at once, so she can't find the angled one and her front distance comes out wrong. With a SHUT wire on pin 10 only, or with one sensor and no SHUT wire, she loses the front sensor when the Pico restarts with the power still on, and she finds it again after you turn the power off and on.

You can also use the little Qwiic plug and cable instead of soldering SDA/SCL/3V3/GND, but the cable adds weight.

## Building tips

- 30 AWG wire everywhere. Keep each wire as short as it can be.
- Cut the motor plugs off and solder the wires straight on. Cover every joint with heat shrink.
- Tape every part and wire on a ring **5 cm below the seam**, like [MJ's drawing](progress/2026-12-22-sensor-and-balloons/README.md#where-the-parts-go). On the seam or above it, she can flip over and stay flipped. Draw the ring first.
- Leave a small loop of wire at each motor so a flap kick doesn't pull a joint.
- Tape each motor to a [stiff card](shopping-list.md#a-card-under-each-motor), then tape the card to the balloon.
- **Keep bare solder off the foil.** Her skin has metal in it, so two bare points touching it could short. Put Kapton tape or thin card under the Pico, the booster and both sensors.
- No hot glue on the balloon, it melts it.
