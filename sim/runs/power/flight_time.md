# How long Belfy flies on one battery (HB-376)

Short answer, all on one full 400 mAh battery:

| How she flies | Battery drain | Minutes | How sure |
|---|---|---|---|
| Floating still, flaps resting (hover) | about 131 mA | **about 155 min** (145 to 170) | medium |
| Cruising, flaps going (any move: forward, back, left, right) | about 544 mA | **about 37 min** (24 to 49) | low |
| Worst case, all 4 flaps at full swing nonstop (harder than any move she makes today) | about 704 mA | **about 29 min** (19 to 38) | low |

A real sim trip with today's brain (seed 0, 3 boxes) flapped on every single step: 59 forward, 5 back, 1 left, 0 rest, 6.5 s to land. So today's brain flies like the cruise row: **plan on about 35 minutes**, and less if the flaps turn out hungrier than my guess.

None of this is measured on her body yet. The flap number is the biggest guess. The USB meter test at the bottom checks it in 10 minutes.

## Which moves drain her most

1. **Any flapping move.** The 4 flap motors are about 3/4 of the drain while she moves.
2. **Turning costs the same as going forward.** The body code turns by flapping one side forward and the other backward, still at the same swing, so all 4 motors work either way.
3. **The hello wiggle** swings one side harder (0.9 instead of 0.6), so it costs a little more than cruising. It only lasts 2.5 s.
4. **A jammed flap** (stuck on tape or a wall) is the one to fear. One stuck motor can pull about 0.43 A by itself. Four would ask for more than the booster can give, so she'd brown out and reset instead of just draining.
5. **Resting is cheap but not free.** Wi-Fi alone is about half of the hover drain.

## Where every number comes from

Labels: **datasheet** (the maker's sheet), **measured** (someone measured it, not on her body), **estimate** (worked out from datasheets), **guess** (my best guess, needs a test).

| Part | Number used | Label | Source |
|---|---|---|---|
| FS0307 motor resting | 5 mA at 4.8 V, 6 mA at 6 V, so 5.3 mA at 5.2 V | datasheet | [FEETECH FS0307 sheet on Pololu](https://www.pololu.com/file/0J1429/FS0307-specs.pdf) |
| FS0307 motor running, no load | 50 mA at 4.8 V, 60 mA at 6 V | datasheet | same sheet, also [RobotShop](https://www.robotshop.com/products/6v-06kgcm-fs0307-analog-servo-motor) and [ServoDatabase](https://servodatabase.com/servo/feetech/fs0307) |
| FS0307 motor stuck (stall) | 400 mA at 4.8 V, 500 mA at 6 V, so 433 mA at 5.2 V | datasheet | same sheet |
| One motor flapping her mylar flap (0.6 swing, 1.2 flaps a second) | 70 mA (50 to 120) | guess | the running number plus short kicks each time the flap flips direction. The air push on a 1 g flap is tiny |
| One motor at full swing | 95 mA (70 to 150) | guess | same idea, bigger and faster swing |
| MiniBoost output | 5.2 V, up to about 1.1 A from a 3.5 V battery | datasheet | [Adafruit 4654](https://www.adafruit.com/product/4654) |
| MiniBoost efficiency | 88% at 100 to 500 mA from 3.7 V, 78% at 1 A | datasheet | same page |
| Pico 2 W with Wi-Fi on | 60 mA (power saving on), 80 mA (power saving off), 38 mA with no Wi-Fi. I use 70 mA, plus her LED and laptop chatter | measured | [peppe8o bench test](https://peppe8o.com/?p=8819), from a LiPo into VSYS, MicroPython, not her Arduino code. The official [Pico 2 W datasheet](https://pip-assets.raspberrypi.com/categories/1088-raspberry-pi-pico-2-w/documents/RP-008304-DS-2-pico-2-w-datasheet.pdf) has no power table |
| VL53L1X ranging | 16 mA typical, 18 mA max while ranging, 20 uA between | datasheet | [ST VL53L1X datasheet, Table 15](https://www.st.com/resource/en/datasheet/vl53l1x.pdf) |
| Both sensors in her code | 33 ms of ranging every 40 ms, so about 13 mA each, 27 mA for both from the battery | estimate | her firmware's `setMeasurementTimingBudget(33000)` and `startContinuous(40)` |
| Buzzer | a few mA, only for half a second | guess | left out, too small to matter |
| Battery size | 400 mAh, 4.2 V full, cuts out at 3.0 V | datasheet | [Adafruit 3898](https://www.adafruit.com/product/3898) |
| Usable battery | 340 mAh (300 to 380) | estimate | her code stops flapping at 3.45 V, which leaves roughly the last 10 to 15% unused. Small cells also give a bit less when pushed hard |
| Battery's top safe drain | not listed | unknown | Adafruit gives only the charge limit (400 mA). Cruising pulls about 1.4 times the battery size per hour |

How a move becomes battery drain: Wi-Fi 70 mA + sensors 27 mA + 4 motors at 5.2 V turned into 3.7 V battery current through an 88% booster (x 1.6).

## Top 3 ways to fly longer

1. **Coast.** She floats, so she keeps drifting after a push. Today's brain flaps 100% of the time. Every 0.1 s she rests instead of flaps saves about 413 mA. Flapping half the time would take her from about 37 to about 60 minutes. In the sim, a small cost for each flapping step would teach this. Biggest win by far.
2. **Gentler flaps.** Cruise at speed 0.4 (her wander speed) instead of 0.6. A smaller, slower swing works the motors less. My guess is 37 to about 45 minutes, but it's a guess until the meter test.
3. **Let the parts that aren't working nap.** Stop sending pulses to the motors while she rests (`servo.detach()`, up to 34 mA saved), make sure Wi-Fi power saving is on (about 10 mA below my middle number), and take a distance reading every 100 ms instead of every 40 ms (about 16 mA). That's up to 60 mA off. It barely helps cruising but stretches hovering from about 155 to about 250 to 285 minutes.

## The cheap real test (USB power meter, about 10 minutes)

Her body is wired so the switch-off USB cable powers everything, motors too. So a $10 USB power meter between the laptop and the Pico sees her whole drain.

1. Flip her switch **OFF**.
2. Plug the USB meter into the laptop, then her cable into the meter.
3. Let her sit still for 1 minute. Write down the meter's mA. That's the hover number.
4. Drive her forward from the remote page for 1 minute. Write down the mA. That's the cruise number.
5. Send "hello" and write down the highest mA. That's the wiggle number.
6. Times each number by 1.35 (5 V from USB versus 3.7 V from the battery), then compare: I expect about 97 mA, 400 mA, and a bit more than 400 mA on the meter.

If the meter tops out near 500 mA, the laptop port is the limit, so use a port or hub that gives 1 A.
7. If the cruise number is way off, change `SERVO_MA["flap"]` in power.py and rerun `python power.py`.

Bonus check of the battery itself: after a real flight, charge her through the same meter. The mAh it counts going back in is about what she used.

## Try it

```
python power.py                      the table
python power.py forward forward idle  any moves, one per 0.1 s
python power.py --trip 0             fly one sim trip with the real brain and price it
```

## Still not proven

- How much a motor really pulls flapping a mylar flap. This decides the cruise number.
- Pico 2 W Wi-Fi drain with her Arduino code (the 60 to 80 mA came from MicroPython).
- How much of the 400 mAh she gets before her 3.45 V stop, and whether a 1.4x drain makes the voltage sag early.
- Whether the SparkFun sensor boards add their own small drain (power light, regulator).
- The booster's real efficiency as the battery runs down.
