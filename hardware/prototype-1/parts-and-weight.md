# Prototype 1 parts and weight check

Weigh every part on a 0.1 g scale before it goes on the balloon. Write the real number in the last column. The estimates come from the briefing and the parts' listings.

## Do this first: the lift test (30 minutes, before buying the rest)

This is the biggest risk. A 36" foil balloon may not lift 85 to 95 g.

- Helium lifts about 1.04 g per liter. A foil balloon's own skin weighs about 30 to 40 g per square meter.
- A **36" round** foil balloon holds about 100 to 120 liters. After its skin, that is roughly **70 to 95 g** of lift.
- A **36" oval** (750 mm long) is much thinner. My rough guess is 40 to 60 liters, so only about **20 to 40 g** of lift. That is less than our 43 to 53 g of parts.
- One real report: a 36" foil balloon carried a 60 g camera, "but only weakly" ([Public Lab](https://publiclab.org/n/14515)).

These are estimates, not facts. So measure it:

1. Fill the balloon. Wait an hour (helium cools and settles).
2. Tie a paper cup under it. Add clay or coins until it hangs still, not rising or falling.
3. Weigh cup + clay + string. That is the real lift. Write it here: ______ g
4. Do it again on day 3 and day 7. The drop is the leak rate.

If the oval gives less than about 60 g, the choices are: a 36" round balloon, a bigger shape (40" or more), two balloons taped together, or cutting parts (see the bottom).

## Weight budget

| # | Part | Qty | Est. each (g) | Est. total (g) | Real (g) |
|---|---|---|---|---|---|
| 1 | XIAO ESP32-S3 Sense with camera board | 1 | 5-7 | 5-7 | |
| 2 | VL53L1X ToF breakout (Pololu size) | 3 | 0.5-1 | 1.5-3 | |
| 3 | Micro digital servo, 3.7 g class | 4 | 3.7-4.5 (with lead) | 15-18 | |
| 4 | Mylar flap, about 170 x 100 mm, plus horn tape | 4 | 0.5-1 | 2-4 | |
| 5 | 1S 3.7 V 400 mAh LiPo | 1 | 9-11 | 9-11 | |
| 6 | Matek 1S-to-5V boost | 1 | 2 | 2 | |
| 7 | Tiny slide switch | 1 | 0.3-0.5 | 0.5 | |
| 8 | 220 uF capacitor (servo rail) | 1 | 0.5-1 | 1 | |
| 9 | Battery check resistors | 2 | 0.1 | 0.2 | |
| 10 | 30 AWG silicone wire (about 3 m in all) | | | 3-4 | |
| 11 | Kapton / packing tape | | | 2-4 | |
| 12 | Clay trim | | | 1-2 | |
| | **Total** | | | **about 42 to 56 g** | |

Compare the total to your measured lift. You want the full rig to sink slowly, 1 to 2 g heavy, so leave room for trim clay.

## Parts checklist

- [ ] 36" foil balloon (buy a round one too if the oval test comes up short)
- [ ] Helium tank
- [ ] XIAO ESP32-S3 **Sense** (the Sense has the camera and mic; the plain one doesn't)
- [ ] 2 or 3 VL53L1X breakouts (must have an XSHUT pin)
- [ ] 4 micro servos: **check the voltage on the listing** (see wiring.md)
- [ ] 1S 400 mAh LiPo with a small JST plug, plus a 1S USB charger
- [ ] Matek 1S-to-5V boost (skip if the servos are 1-cell servos)
- [ ] Tiny slide switch, 220 uF cap, two 100k resistors
- [ ] 30 AWG silicone wire, heat shrink, Kapton tape, clear packing tape, modeling clay
- [ ] 0.1 g scale (about $10 to $15)

## If it's too heavy, cut in this order

1. Drop the third ToF sensor (center + one side still sees walls). Saves about 1 g.
2. Swap 3.7 g servos for 1.7 to 2.2 g ultra micro servos (HobbyKing sells them). Saves about 7 to 8 g, but they are weaker, so test flap size.
3. Use a 250 mAh battery. Saves about 3 to 4 g, costs flight time.
4. Run rear flaps only (2 servos) for the first lift and turn test. Saves about 9 g.
