# Prototype 1 shopping list (no dock)

Goal 1: Belfy floats and moves around the room. Goal 2: when you call or clap, she chirps back, turns and comes to you.

Micro Center stock is for the **Duluth, GA** store, checked on Dec 21, 2026. Stock changes fast, so check the app before you drive. Online prices are list prices from the maker's site or rough estimates (marked "about").

## Buy first, before everything else (lift test)

| Item | Qty | Where | About |
|---|---|---|---|
| 36" **round** foil balloon | 2 | Online or a party store | $5-10 each |
| 36" **oval** foil balloon (to compare) | 1 | Online or a party store | $5-10 |
| Disposable helium tank (the bigger size) | 1 | Walmart or a party store | $35-45 |
| 0.01 g jewelry scale | 1 | Online or Walmart | $10-15 |

Do the cup test in [parts-and-weight.md](parts-and-weight.md). If even the round one lifts less than about 60 g, stop and tell Tory before buying the rest.

## Everything on Belfy

| # | Item | Qty | Why | Where | Price |
|---|---|---|---|---|---|
| 1 | Seeed XIAO ESP32-S3 **Sense** (camera + mic) | 1 (2 if you want a spare) | Her brain, eyes and ears | **Online only.** Duluth has the plain XIAO ESP32-S3, but it has no camera or mic and was out of stock | about $14-20 |
| 2 | FEETECH FS0307 sub-micro servo (4.4 g, works on 5 V) | 4 (+1 spare) | Moves the 4 flaps | **Online only** ([Pololu](https://www.pololu.com/product/3420)). Duluth only has 9 g servos, too heavy: 4 of them would weigh 36 g | $9.95 each |
| 3 | VL53L1X distance sensor, Pololu carrier (0.5 g) | 2-3 | Sees walls so she backs away | Online ([Pololu](https://www.pololu.com/product/3415)). Or **Duluth**: SparkFun VL53L1X Qwiic, only 2 in stock, heavier board | $22.95 online, $29.99 Duluth |
| 4 | 3.7 V 400 mAh LiPo (Adafruit #3898 or similar, JST plug) | 2 | Power, one flying and one charging | **Online only.** Duluth only has big 2000 mAh+ packs | about $7 each |
| 5 | 1S to 5 V boost, about 1 A (Matek, or Adafruit MiniBoost) | 1 | 5 V for the servos | **Online only.** Duluth's PowerBoost boards are bigger than we need | about $4-9 |
| 6 | Piezo buzzer, small | 1 | The "I heard you" chirp | **Duluth**: Leo Sales PCB Piezo Buzzer 9 x 5.5 mm, 10 pack, SKU 714436 | $5.99 |
| 7 | Tiny slide switch, 220 uF cap, two 100k resistors | 1 each | On/off, steady servo power, battery check | Ask at the Duluth parts wall, or online | about $5 |
| 8 | Flat Mylar for flaps | 4 flaps | Flaps | Cut from a spare foil balloon | free |

## Building supplies

| Item | Where | Price |
|---|---|---|
| 30 AWG silicone wire, black | **Duluth**: Adafruit 50 ft, SKU 176974 (3 in stock) | $4.99 |
| 30 AWG silicone wire, red | **Duluth**: Adafruit 50 ft, SKU 198077 (1 in stock) | $4.99 |
| Polyimide (Kapton) tape | **Duluth**: iFixit 0.5 in, SKU 742718 (5 in stock) | $9.99 |
| Heat shrink, small sizes | **Duluth**: Leo Sales 1/16" x 1" assorted, SKU 797449 (4 in stock) | $3.99 |
| 1-cell LiPo USB charger | **Duluth**: MCM 5V USB Li-Poly charger, SKU 849059 (3 in stock). Check it has the same plug as the battery | $5.99 |
| Clear packing tape, modeling clay | Walmart or any store | about $8 |
| Soldering iron, solder, wire strippers | Free at Georgia State's EXLAB | free |

## Your Micro Center Duluth trip

1. Adafruit 30 AWG silicone wire, black, SKU 176974, $4.99
2. Adafruit 30 AWG silicone wire, red, SKU 198077, $4.99
3. iFixit polyimide (Kapton) tape 0.5 in, SKU 742718, $9.99
4. Leo Sales heat shrink 1/16" x 1" assorted, SKU 797449, $3.99
5. Leo Sales PCB piezo buzzer 9 x 5.5 mm, 10 pack, SKU 714436, $5.99
6. SparkFun VL53L1X distance sensor, SKU 109512, $29.99 each, buy both (only 2 in stock). Then skip the Pololu sensors online.
7. Ask in store: tiny slide switch, 220 uF capacitor, 100k resistors

About **$96** before tax with the 2 sensors. No charger needed: the XIAO charges the battery through its own USB-C cable (slow, about 8 hours).

## Online order

XIAO ESP32-S3 Sense, 5 FS0307 servos, 3 Pololu VL53L1X, 2 LiPo 400 mAh, 1 boost, balloons, scale. About **$180-200** with 3 sensors, or about $160-175 with 2.

## All in

About **$250-290** with helium and the spares, or about $220 for the bare minimum (2 sensors, no spares). That's above the $129-179 in the first briefing, mostly because of the spares, the third sensor and testing two balloon shapes.

## How the voice reply works

The mic on the XIAO hears a clap or a loud "Hey Belfy". She chirps back right away on the piezo, starts a slow spin, and the laptop spots your face and steers her to you. The buzzer adds about 1 g and needs one pin (D6). Real speech ("hi!") would need a small amp and speaker (about 4 g more) and 3 more pins, so it waits for Prototype 2.
