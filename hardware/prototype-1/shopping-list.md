# Prototype 1 shopping list (no dock)

Goal 1: Belfy floats and moves around the room. Goal 2: when you call "Hey Belfy" or clap, she chirps back and wiggles.

The brain is the laptop. Her body carries only a Pico 2 W, flap motors, a distance sensor, a buzzer and a battery. She starts with 2 side flaps and the front sensor.

Micro Center stock is for the **Duluth, GA** store, checked on Dec 21, 2026.

## Already bought (Dec 21, [photo](progress/2026-12-21-first-beep/photos/parts-we-bought.jpg))

- 2 Raspberry Pi Pico 2 W (one is soldered and answers "Hey Belfy") and a micro-USB data cable
- 2 SparkFun VL53L1X distance sensors
- Adafruit 30 AWG silicone wire, black, 50 ft (mark both ends of every plus wire with tape, no red needed)
- iFixit Kapton tape 0.5", clear packing tape and solder
- Heat shrink 1/16" 10 pack
- Mini piezo buzzer 10 pack
- 4 mini ON/OFF push switches. They don't show a number, so [test them](PARTS-DAY.md#2-make-and-weigh) first

## Still to get at Micro Center Duluth

1. Parts wall: 1 220 uF capacitor that says 10 V or more, two 100k resistors that say **1 percent**. No slide switch: many are made for only 0.3 A, and she can pull 1.5.
2. 2 small Schottky diodes, one is a spare: 1N5817, 1N5818 or 1N5819. It stops USB power from running the flaps ([why](wiring.md#power)). None on the wall? [SparkFun](https://www.sparkfun.com/products/10926) has it for $0.30.
3. A multimeter, unless you can borrow one. It needs DC volts, ohms, a 10 A socket, a diode sign and a beep when two points touch. [SparkFun's basic one](https://www.sparkfun.com/products/12966) does it all for $21.50.
4. Only if the EXLAB is closed over break: [Weller 30W soldering kit](https://www.microcenter.com/product/658828/weller-30w-soldering-iron-kit), $24.99. You also need side cutters and a wire stripper that goes down to 30 AWG.

## Walmart and a balloon store (lift test, do this first)

- 1 or 2 36" **round** foil balloons, not oval
- **Helium from a store that fills balloons. Ask what percent helium they use.** The closer to 100, the better. Under 95 may not lift her. Call first and ask if they'll fill a balloon you bring in.
- 0.01 g jewelry scale, unless you own the one from the Dec 22 weigh-in
- 25 to 40 g of modeling clay
- **Sewing thread**, to hold her on every flight. Not cotton string: hanging loose, it pulls harder than 2 flaps push (worked out)
- Printer paper, for trim strips
- Index cards, for the motors to sit on

**Don't buy the throwaway helium tank.** Balloon Time only promises ["not less than 80 percent helium"](https://www.balloontime.com/products/jumbo-helium-tank), and the rest is air. With that she may stay on the floor:

| Helium | One 36" round balloon lifts | Her parts with 2 flaps | With 4 flaps |
|---|---|---|---|
| From a store, close to pure | 66 to 73 g | 42 to 48 g | 59 to 64 g |
| From a store, 95 percent | 60 to 67 g | 42 to 48 g | 59 to 64 g |
| Throwaway tank, 80 percent | 42 to 49 g | 42 to 48 g | 59 to 64 g |

This is math, not a test. Each percent of air costs her about 1.2 g, and Duluth's height costs about 4 g more. Heavier foil can cost more too, so plan on 51 to 73 g. **64 g or more is the number for 4 flaps.** Weigh the lift before you tape anything on.

## Ordered online (Dec 26 list)

The parts are ordered. We don't know yet which booster, motors or balloon come, so [check the boxes](PARTS-DAY.md#1-check-what-came) first. This was the list:

| Item | Qty | Link | Price |
|---|---|---|---|
| FEETECH FS0307 flap motor (4.4 g, runs on 5 V) | 5 | [Pololu](https://www.pololu.com/product/3420) | $9.35 each for 5 |
| Pololu U1V11F5 5 V booster for the motors ([why this one](wiring.md#power)) | 1 | [Pololu](https://www.pololu.com/product/2562) | $8.95 |
| 400 mAh 1-cell battery (8.2 g) | 2 | [Adafruit](https://www.adafruit.com/product/3898) | $6.95 each |
| USB-C battery charger (same plug as the battery) | 1 | [Adafruit](https://www.adafruit.com/product/4410) | $5.95 |
| Battery plug cable, bare wires on one end, 28 AWG. One for the plug, one for short thick wire | 2 | [Adafruit](https://www.adafruit.com/product/3814) | $0.75 each |
| Backup: 9 g motor, TowerPro SG92R. Fly only 2 | 2 | [Adafruit](https://www.adafruit.com/product/169) | $5.95 each |
| Backup: MiniBoost 5 V booster (1 g) | 1 | [Adafruit](https://www.adafruit.com/product/4654) | $3.95 |
| 36" round silver foil balloon, Qualatex | 2 | [Balloon Warehouse](https://balloonwarehouse.com/product/36-silver-round-foil-balloon/) | $4.98 each |
| Clear film for the flaps, 1.0 to 1.2 mil thick, 20" x 100 ft roll (CR20C), or any clear gift film where a whole flap is 1 g or less | 1 | [Nashville Wraps](https://www.nashvillewraps.com/cellophane/clear-cello-rolls/p-712/cr20c) | $8.00 |
| Solid carbon rod for the flaps, 1 mm thick, 1 m long, or thin wood skewers if a whole flap is 1 g or less | 2 | [ReadyMadeRC](https://www.readymaderc.com/products/details/86486-carbon-fiber-solid-rod-1mm-1m-long) | $0.86 each |

About **$97**, or **$113** with the 2 backups, before shipping and tax. Prices read on Dec 26, 2026, except the film's (Dec 23).

The mailed balloon can come as late as January 11 (worked out). So call stores near you for a 36 inch round one. None by Wednesday, December 30? Use your two 28 inch ones, [plan B](PARTS-DAY.md#plan-b-two-28-inch-balloons).

**Don't buy** a battery or charger from another brand. Plus and minus can be swapped in the plug, and that can ruin the battery.

### The flaps

Make 2 now, and 2 more after the goals are filmed. One flap should weigh **1 g or less**, so weigh the first one before you cut the next.

1. Cut the film to 170 x 100 mm. That's 0.4 to 0.5 g.
2. Cut a 17 cm and a 10 cm piece of rod. Wrap the spot in tape before you cut, so it doesn't splinter. Tape the long one along the top edge and the short one down the end by the motor. Both are about 0.3 g.
3. Tape the long rod to the motor's plastic arm. Cover the rod ends with tape so they can't poke the balloon.
4. Hold it by the arm and swing it. If the far corner folds, move the short rod further out.

Skip the 2.5 and 3 mil gift wrap: the film alone is 1 g or more. Nobody has built this flap yet, so the grams come from its size.

### A card under each motor

Foil is soft, so a motor taped straight to it may rock instead of moving the flap. Cut one index card square for each motor, about 5 x 5 cm. Tape the motor to the card, then the card to the balloon. One is about 0.5 g. Double it if it bends.

### The turn sensor (don't buy it yet)

It feels how fast she turns, so she can turn on purpose. The one we looked at is [Pololu's LSM6DSO](https://www.pololu.com/product/2798), $19.95. It shares the two distance sensor wires (SDA and SCL) and its address is 0x6B, so it doesn't clash with them. Her code can't read it yet. It adds up small errors over time, so it knows "I turned about 90 degrees", not where north is.

Other choices, checked on Dec 21, 2026:

| Sensor | Price | Weight | Address | Catch |
|---|---|---|---|---|
| [SparkFun BNO086](https://www.microcenter.com/product/717580/sparkfun-electronics-vr-imu-breakout-bno086-(qwiic)) | $34.99 | 3 g | 0x4B | 1 at the Duluth store. Works out her heading by itself, but it's heavier and costs more |
| [Pimoroni Multi-Sensor Stick](https://www.microcenter.com/product/694656/pimoroni-multi-sensor-stick-(bme280-ltr559-lsm6ds3)) | $20.99 | About 4 g on the maker's site, may include the bag | 0x6A | 2 at the Duluth store. It's 52 mm long, with 2 extra sensors she doesn't need |

The cheaper Adafruit ones (4503 and 4438, 1.7 g) were sold out.

## Not needed anymore

- XIAO ESP32-S3 Sense: only needed if we put a camera on her later.
- Pololu distance sensors: you bought the SparkFun ones.

## How the voice reply works

The laptop's mic listens. A loud "Hey Belfy" or a clap makes the laptop tell Belfy "hello" over Wi-Fi, and she chirps on the buzzer and wiggles her flaps. It reacts to loudness for now, not the exact words. Turning to face you needs a camera, so that comes after she flies.
