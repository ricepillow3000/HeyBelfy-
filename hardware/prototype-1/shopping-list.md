# Prototype 1 shopping list (no dock)

Goal 1: Belfy floats and moves around the room. Goal 2: when you call "Hey Belfy" or clap, she chirps back and wiggles.

The brain is the laptop. Her body carries only a Pico 2 W, 4 flap motors, 2 distance sensors, a buzzer and a battery.

Micro Center stock is for the **Duluth, GA** store, checked on Dec 21, 2026.

## Already bought (Dec 21, [photo](progress/2026-12-21-first-beep/photos/parts-we-bought.jpg))

- 2 Raspberry Pi Pico 2 W (one is soldered and answers "Hey Belfy") and a micro-USB data cable
- 2 SparkFun VL53L1X distance sensors
- Adafruit 30 AWG silicone wire, black, 50 ft (mark both ends of every plus wire with tape, no red needed)
- iFixit Kapton tape 0.5", clear packing tape and solder
- Heat shrink 1/16" 10 pack
- Mini piezo buzzer 10 pack
- 4 mini ON/OFF push switches

## Still to get at Micro Center Duluth

1. Parts wall: 1 tiny slide switch, 1 220 uF capacitor, two 100k resistors.
2. 1 small Schottky diode: 1N5817, 1N5818 or 1N5819. It stops USB power from running the flaps ([why](wiring.md#power)). None on the wall? [SparkFun](https://www.sparkfun.com/products/10926) has it for $0.30.
3. A multimeter, unless you can borrow one. It needs DC volts and a beep when two points touch. [SparkFun's basic one](https://www.sparkfun.com/products/12966) does both for $21.50, and any cheap one like it is fine.
4. Only if the EXLAB is closed over break: [Weller 30W soldering kit](https://www.microcenter.com/product/658828/weller-30w-soldering-iron-kit), $24.99, and a wire stripper that goes down to 30 AWG.

## Walmart and a balloon store (lift test, do this first)

- 2 36" **round** foil balloons, 1 oval to compare
- **Helium from a store that fills balloons. Ask what percent helium they use.** The closer to 100, the better. Under 95 may not lift her. Call first and ask if they'll fill a balloon you bring in.
- 0.01 g jewelry scale, unless you own the one from the Dec 22 weigh-in
- 25 to 40 g of modeling clay. She should need 5 to 21 g of it.
- 2 m of light string, to hold her on for the first float
- Index cards, for the motors to sit on

**Don't buy the throwaway helium tank.** Balloon Time only promises ["not less than 80 percent helium"](https://www.balloontime.com/products/jumbo-helium-tank), and the rest is air. With that she stays on the floor:

| Helium | One 36" round balloon lifts | Her parts weigh |
|---|---|---|
| From a store, close to pure | 66 to 73 g | 52 to 61 g |
| From a store, 95 percent | 60 to 67 g | 52 to 61 g |
| Throwaway tank, 80 percent | 42 to 49 g | 52 to 61 g |

This is math, not a test. Each percent of air costs her about 1.2 g, and Duluth's height costs about 2 to 3 g more (my guess). At 95 percent there may be nothing to spare, so weigh the lift before you tape anything on.

## Order online (not sold nearby in a light enough size)

| Item | Qty | Link | Price |
|---|---|---|---|
| FEETECH FS0307 flap motor (4.4 g, runs on 5 V) | 5 | [Pololu](https://www.pololu.com/product/3420) | $9.35 each for 5 |
| 400 mAh 1-cell battery (8.2 g) | 2 | [Adafruit](https://www.adafruit.com/product/3898) | $6.95 each |
| MiniBoost 5 V booster for the motors (1 g) | 1 | [Adafruit](https://www.adafruit.com/product/4654) | $3.95 |
| USB-C battery charger (same plug as the battery) | 1 | [Adafruit](https://www.adafruit.com/product/4410) | $5.95 |
| Battery extension cable, so the battery can unplug to charge | 1 | [Adafruit](https://www.adafruit.com/product/1131) | $1.95 |
| 36" round silver foil balloon, Qualatex (66 g of lift on its chart) | 2 | [Balloon Warehouse](https://balloonwarehouse.com/product/36-silver-round-foil-balloon/) | $4.98 each |
| Clear film for the flaps, 1.0 to 1.2 mil thick, 20" x 100 ft roll (CR20C) | 1 | [Nashville Wraps](https://www.nashvillewraps.com/cellophane/clear-cello-rolls/p-712/cr20c) | $8.00 |
| Solid carbon rod for the flaps, 1 mm thick, 1 m long | 2 | [ReadyMadeRC](https://www.readymaderc.com/products/details/86486-carbon-fiber-solid-rod-1mm-1m-long) | $0.86 each |
| Optional: LSM6DSO turn sensor (0.6 g, runs on 3.3 V) | 1 | [Pololu](https://www.pololu.com/product/2798) | $19.95 |

About **$92 plus shipping**, or **$112** with the turn sensor. Pick the fastest shipping. Prices checked on Dec 23, 2026, except the turn sensor's.

Battery in person instead: Atlanta Hobby in Cumming lists a [HobbyZone 1S 400 mAh](https://www.atlantahobby.com/products/1-cell-400mah-1s-lipo-battery-molex-51005) for $4.99. Call first (678-513-4450), the site doesn't show stock. It has a different plug, so you'd also need their matching charger.

### The flaps

Make 4. One flap should weigh **1 g or less**, so weigh the first one before you cut the rest.

1. Cut the film to 170 x 100 mm. That's 0.4 to 0.5 g.
2. Cut a 17 cm and a 10 cm piece of rod. Wrap the spot in tape before you cut, so it doesn't splinter. Tape the long one along the top edge and the short one down the end by the motor. Both are about 0.3 g.
3. Tape the long rod to the motor's plastic arm. Cover the rod ends with tape so they can't poke the balloon.
4. Hold it by the arm and swing it. If the far corner folds, move the short rod further out.

Skip the 2.5 and 3 mil gift wrap: the film alone is 1 g or more. Nobody has built this flap yet, so the grams come from its size.

### A card under each motor

Foil is soft, so a motor taped straight to it may rock instead of moving the flap. Cut 4 index card squares, about 5 x 5 cm. Tape the motor to the card, then the card to the balloon. One is about 0.5 g. Double it if it bends.

### The turn sensor

It feels how fast she turns, so she can turn on purpose. It ships with the motors, shares the two distance sensor wires (SDA and SCL) and its address is 0x6B, so it doesn't clash with them. Her code can't read it yet. It adds up small errors over time, so it knows "I turned about 90 degrees", not where north is.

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
