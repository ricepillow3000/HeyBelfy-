# Prototype 1 shopping list (no dock)

Goal 1: Belfy floats and moves around the room. Goal 2: when you call "Hey Belfy" or clap, she chirps back and wiggles.

The brain is the laptop. Her body carries only a Pico 2 W, 4 flap motors, 2 distance sensors, a buzzer and a battery.

Micro Center stock is for the **Duluth, GA** store, checked on Dec 21, 2026.

## Already bought at Micro Center Duluth (Dec 21)

- 2 SparkFun VL53L1X distance sensors
- Adafruit 30 AWG silicone wire, black, 50 ft (mark plus wires with tape, no red needed)
- iFixit Kapton tape 0.5"
- Heat shrink 1/16" 10 pack
- Mini piezo buzzer 10 pack

## Still to get at Micro Center Duluth

1. [Raspberry Pi Pico 2 W](https://www.microcenter.com/product/687384/raspberry-pi-pico-2-w), SKU 774067, $5.99, buy 2. The name must end in **W** (Wi-Fi).
2. Micro-USB **data** cable, if you don't have one (the Pico uses micro-USB, not USB-C).
3. Parts wall: 1 tiny slide switch, 1 220 uF capacitor, two 100k resistors.
4. Only if the EXLAB is closed over break: [Weller 30W soldering kit](https://www.microcenter.com/product/658828/weller-30w-soldering-iron-kit), $24.99, and a wire stripper that goes down to 30 AWG.

## Walmart (lift test, do this first)

- 2 36" **round** foil balloons, 1 oval to compare
- Disposable helium tank (the bigger size)
- 0.01 g jewelry scale
- Clear packing tape, modeling clay

## Order online (not sold nearby in a light enough size)

| Item | Qty | Link | Price |
|---|---|---|---|
| FEETECH FS0307 flap motor (4.4 g, runs on 5 V) | 5 | [Pololu](https://www.pololu.com/product/3420) | $9.35 each for 5 |
| 400 mAh 1-cell battery (8.2 g) | 2 | [Adafruit](https://www.adafruit.com/product/3898) | $6.95 each |
| MiniBoost 5 V booster for the motors (1 g) | 1 | [Adafruit](https://www.adafruit.com/product/4654) | $3.95 |
| USB-C battery charger (same plug as the battery) | 1 | [Adafruit](https://www.adafruit.com/product/4410) | $5.95 |
| Battery extension cable, so the battery can unplug to charge | 1 | [Adafruit](https://www.adafruit.com/product/1131) | $1.95 |
| 36" round silver foil balloon, Qualatex (66 g of lift on its chart) | 2 | [Balloon Warehouse](https://balloonwarehouse.com/product/36-silver-round-foil-balloon/) | $4.98 each |
| Optional: LSM6DSO turn sensor (0.6 g, runs on 3.3 V) | 1 | [Pololu](https://www.pololu.com/product/2798) | $19.95 |

About **$82 plus shipping**, or **$102** with the turn sensor. Pick the fastest shipping.

Battery in person instead: Atlanta Hobby in Cumming lists a [HobbyZone 1S 400 mAh](https://www.atlantahobby.com/products/1-cell-400mah-1s-lipo-battery-molex-51005) for $4.99. Call first (678-513-4450), the site doesn't show stock. It has a different plug, so you'd also need their matching charger.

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
