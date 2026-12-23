# Her first sensor and the balloon test (Dec 22, 2026)

Belfy can sense a hand and chirp, and we know how much her balloons can lift.

John, please check the parts marked **Check this**.

## What we did
1. Soldered the first distance sensor to the Pico with 4 wires.
2. Tested it. She chirped 3 times at start, both lights stayed on, and she chirped each time a hand came close. Nothing got hot.
3. Loaded the main program. She answered "Hey Belfy" 5 out of 5 times. More on [that page](../2026-12-22-hey-belfy/README.md).
4. Weighed her parts and tested the lift of two 28 inch balloons.
5. Picked a layout with the weight spread evenly around her body.

![The sensor](photos/sensor-soldered.jpg)
![The Pico](photos/pico-soldered.jpg)

## Sensor wiring

| Sensor | Pico hole |
|---|---|
| SDA | 6 |
| SCL | 7 |
| GND | 8 |
| 3.3V | 36 |

![Sensor to Pico](diagrams/sensor-to-pico.png)

## What we measured

| What | Grams |
|---|---|
| Pico, buzzer, sensor 1 and wires | 6.8 |
| Sensor 2 | 2.4 |
| Lift of balloon 1 | about 26 (sank very slowly at 26.5) |
| Lift of balloon 2 | about 26.3 |

![Balloon test](diagrams/balloon-weight-test.png)
![Taping the ribbon](diagrams/tape-the-ribbon.png)

## Where the parts go

MJ wants everything taped on her body, spread evenly, with nothing hanging and nothing piled on her belly.

![Layout](diagrams/belfy-body-layout.png)

## Check this
- **One 36 inch round balloon instead of two 28 inch ones.** John said yes for the sim. Two 28s lift about 52 g, and she should weigh about 52 g, so there's nothing to spare. Qualatex says a 36 inch round lifts 66 g. We haven't tested one.
- **The ring of parts sits about 2 in (5 cm) below the seam.** If the weight is even top and bottom, she could flip and stay flipped.
- **The sim.** Done: John picked one 36 inch balloon, so [the sim flies that now](../../../../sim/runs/real_body/LAPTOP.md).
- **The order.** It's in the [shopping list](../../shopping-list.md), about $82 plus shipping. We still need a store that will fill a balloon we bring in.

Her 52 g is part measured and part guess. The motors, battery and booster use the sellers' numbers. The flaps, tape and long wires are guesses.

## What's next
1. Test balloon 1 again to see how much lift it loses in a day.
2. Order the parts once MJ and John both say yes.
3. Solder the second sensor.
4. Teach the laptop the words "Hey Belfy".
