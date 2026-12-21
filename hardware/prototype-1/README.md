# Belfy Prototype 1: the flight test rig

One 36" foil balloon with everything taped on the outside. It has to prove three things before Jan 11, 2027:

1. Helium lift, trimmed so she drifts down slowly when she rests.
2. She flaps around on her own and backs away from walls.
3. A clap or a loud "Hey Belfy" makes her chirp back, spin, find your face and come to you.

## What's here

| File | What it is |
|---|---|
| [wiring.md](wiring.md) | Pin by pin wiring and power |
| [parts-and-weight.md](parts-and-weight.md) | Lift test (do this first), weight budget, parts list |
| [shopping-list.md](shopping-list.md) | What to buy, with a Micro Center Duluth list |
| [firmware/belfy_p1](firmware/belfy_p1) | Arduino code for the XIAO |
| [laptop](laptop) | Python face lock that steers her to you |

## Biggest risk first

A 36" **oval** foil balloon probably lifts only 20 to 40 g, and the parts weigh about 42 to 56 g. A 36" **round** one lifts more. Please run the 30 minute cup test in [parts-and-weight.md](parts-and-weight.md) before buying the rest.

## Set up the board (Arduino IDE)

1. Install the board package "esp32" by Espressif, version 3.x.
2. Install the library "VL53L1X" by Pololu.
3. Tools menu: Board "XIAO_ESP32S3", PSRAM "OPI PSRAM" (the camera needs it).
4. Copy `secrets.example.h` to `secrets.h` and put your 2.4 GHz Wi-Fi in it.
5. Upload, open the Serial Monitor at 115200. It prints Belfy's address.
6. Open that address in a browser: live video, distance numbers and buttons.

The code compiles clean on esp32 board package 3.3.13. It has not run on a real board yet, so expect to tune it.

## Bench test before flying (balloon off)

1. **Servos:** press "forward". All 4 flaps should push backward fast and come back slow. If one pushes the wrong way, flip its sign in `SERVO_DIR`. If a flap isn't straight at rest, change its `SERVO_CENTER_US`.
2. **Sensors:** move your hand in front of each ToF. The left/center/right numbers on the page should drop.
3. **Mic:** clap once. The mode should switch to "search" and the flaps should turn her right. If normal talking sets it off, raise `CLAP_RATIO`.
4. **Safety:** press "forward", then close the browser. Flaps should stop within 1.5 seconds.

## The face lock (laptop)

```
cd hardware/prototype-1/laptop
pip install -r requirements.txt
python ../../../sim/eyes/fetch.py      # gets the face finder once
python face_lock.py --ip <Belfy's address>
```

It uses the same face finder as `sim/eyes` (it scored 100% on our test photos). Clap, or press space, and she spins. When the laptop sees a face it turns her toward it and moves her closer, then holds about 0.9 m away. w/a/s/d drives by hand, x stops, q quits.

## How the flaps make thrust

Flapping a flat flap back and forth evenly goes nowhere. So each flap pushes back fast (35% of the time) and returns slowly (65%). Turning works like a rowing boat: push harder on one side. Reverse just swaps the fast and slow halves. The floppy Mylar helps too: it bends on the slow return, which is how Air Swimmers toys move.

## Flight test day

- Still room, AC and ceiling fans off, doors closed.
- Trim with clay until she sinks very slowly when the flaps stop.
- Start with `FLAP_HZ` at 1.2 and `SERVO_SWING_US` at 400, then tune.
- Film every flight and write down: battery time, how fast she turns, how close she gets to walls.
