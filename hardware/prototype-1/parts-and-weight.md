# Prototype 1 parts and weight check

Weigh every part on a 0.1 g scale before it goes on the balloon. Write the real number in the last column. The estimates come from the briefing and the parts' listings.

## What we measured (Dec 22, 2026)

- Pico, buzzer, distance sensor 1 and their wires, all together: **6.8 g**
- Distance sensor 2 alone: **2.4 g**
- Two store-filled 28" round foil balloons: about **26 g** of lift each, about **52 g** together
- Qualatex says its 36" round foil balloon lifts **66 g** ([chart](https://www.balloons.com/docs/Qualatex-Helium-Chart.pdf)). We haven't tested one yet.

With wires going all the way around her body, plan on about **52 to 61 g** before clay. So the plan is one 36" round balloon. Where each part goes is in [this page](progress/2026-12-22-sensor-and-balloons/README.md).

## Do this first: the lift test (30 minutes, before buying the rest)

This is the biggest risk. A weak balloon can't lift her 52 to 61 g.

- Pure helium lifts about 1.04 g per liter. A throwaway party tank can be 80 percent helium, and that's [too weak for her](shopping-list.md#walmart-and-a-balloon-store-lift-test-do-this-first). A foil balloon's own skin weighs about 30 to 40 g per square meter.
- A **36" round** foil balloon holds about 116 liters. After its skin, that is roughly **66 to 73 g** of lift.
- A **36" oval** (750 mm long) is much thinner. My rough guess is 40 to 60 liters, so only about **20 to 40 g** of lift. That is less than our 52 to 61 g of parts.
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
| 1 | Raspberry Pi Pico 2 W (no headers) | 1 | 3-4 | 3-4 | 6.8 with the buzzer, 1 sensor and wires |
| 2 | SparkFun VL53L1X distance sensor | 2 | 1-3 | 2-6 | 2.4 each |
| 3 | Micro digital servo, 3.7 g class | 4 | 3.7-4.5 (with lead) | 15-18 | |
| 4 | [Flap](shopping-list.md#the-flaps), 170 x 100 mm film, 2 thin rods and tape | 4 | 0.8-1 | 3-4 | |
| 5 | 1S 3.7 V 400 mAh LiPo (Adafruit, 8.2 g) | 1 | 8.2 | 8.2 | |
| 6 | Adafruit MiniBoost 5 V | 1 | 1 | 1 | |
| 7 | Tiny slide switch | 1 | 0.3-0.5 | 0.5 | |
| 8 | 220 uF capacitor (servo rail) | 1 | 0.5-1 | 1 | |
| 9 | Battery check resistors, and the small diode | 3 | 0.1-0.3 | 0.5 | |
| 10 | 30 AWG silicone wire (my guess from MJ's drawing: 8 to 9 m in all, 1 to 1.2 g a meter) | | | 8-11 | |
| 11 | Kapton / packing tape | | | 2-4 | |
| 12 | Clay, whatever lift is left over | | | 5-21 | |
| 13 | Piezo buzzer | 1 | 0.5-1 | 0.5-1 | |
| 14 | Optional: Pololu LSM6DSO turn sensor (no header pins) | 1 | 0.6 | 0.6 | |
| 15 | Stiff card under each motor | 4 | 0.5-1 | 2-4 | |
| | **Total before clay**, with the real grams for rows 1, 2 and 13 | | | **about 52 to 61 g** | |

Compare the total to your measured lift. You want her to hover, or sink very slowly: at most about 0.1 g heavy. Her flaps only push forward, so they can't hold her up. By my estimate, 1 to 2 g heavy puts her on the floor in about 6 to 10 seconds, and 0.1 g heavy takes about 30.

With store helium you'll have 5 to 21 g of lift left over. Hold her on a string, fill that with clay, and add the last bit in tiny crumbs. Trim her right before each flight, because warming or cooling the room by 1 C changes her lift by about 0.4 g.

## Parts checklist

See [shopping-list.md](shopping-list.md).

## If it's too heavy, cut in this order

1. Use the Qwiic cables less: solder short wires to the sensors instead. Saves about 1 g.
2. Swap 3.7 g servos for 1.7 to 2.2 g ultra micro servos (HobbyKing sells them). Saves about 7 to 8 g, but they are weaker, so test flap size.
3. Use a 250 mAh battery. Saves about 3 to 4 g, costs flight time.
4. Run rear flaps only (2 servos) for the first lift and turn test. Saves about 9 g.
