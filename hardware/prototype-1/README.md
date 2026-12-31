# Belfy Prototype 1: the flight test rig

One 36" foil balloon with everything taped on the outside. The brain is the laptop. Her body only carries a tiny Wi-Fi controller (Raspberry Pi Pico 2 W), flap motors, a distance sensor, a buzzer and a battery. She starts with 2 side flaps and the front sensor. Two more flaps and a second sensor come after her goals are filmed.

What she has to prove before Jan 11, 2027:

1. Helium lift, trimmed so she drifts down slowly when she rests.
2. She flaps around on her own and backs away from walls.
3. When you call "Hey Belfy" (or clap), she chirps back and does a happy wiggle.

Turning to face you needs a camera. That's the next step after she flies (see [wiring-xiao-camera.md](wiring-xiao-camera.md)).

## What's here

| File | What it is |
|---|---|
| [shopping-list.md](shopping-list.md) | What we ordered, and how to make the flaps |
| [PARTS-DAY.md](PARTS-DAY.md) | When the parts arrive: every step in order, from the boxes to filming her goals, with a one page flight day checklist |
| [parts-and-weight.md](parts-and-weight.md) | The lift test (do this first) and the weight budget |
| [wiring.md](wiring.md) | Which wire goes where |
| [firmware/belfy_pico](firmware/belfy_pico) | Code for her body (the Pico) |
| [laptop/belfy_remote.py](laptop/belfy_remote.py) | Her brain: listens for "Hey Belfy" and drives her |
| [laptop/sim_brain.py](laptop/sim_brain.py) | Her trained brain for the real room. It only uses her two distance sensors |
| [laptop/fish.py](laptop/fish.py) | A little phone page: a friend sends her a fish and she chirps |
| [firmware/xiao_camera_later](firmware/xiao_camera_later), [laptop/face_lock.py](laptop/face_lock.py) | Later: the camera version that turns to your face |
| [progress/2026-12-21-first-beep](progress/2026-12-21-first-beep/README.md) | Night 1: photos, soldering pictures and her first beep |
| [progress/2026-12-22-sensor-and-balloons](progress/2026-12-22-sensor-and-balloons/README.md) | Night 2: her first sensor, the balloon lift test and where each part goes |
| [progress/2026-12-22-hey-belfy](progress/2026-12-22-hey-belfy/README.md) | Night 2: she answers "Hey Belfy" |

## Load the body code (Arduino IDE)

1. File > Preferences > "Additional boards manager URLs", add: `https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json`
2. Tools > Board > Boards Manager: install "Raspberry Pi Pico/RP2040/RP2350" by Earle F. Philhower.
3. Library Manager: install "VL53L1X" by Pololu.
4. In `firmware/belfy_pico`, copy `secrets.example.h` to `secrets.h` and put your Wi-Fi name and password in it (2.4 GHz Wi-Fi).
5. **Unplug the battery.** Switch OFF isn't enough ([why](wiring.md#power)). Plug the Pico into the laptop with a micro-USB data cable.
6. Tools > Board: "Raspberry Pi Pico 2W". Pick the port, then Upload.
7. Open the Serial Monitor (115200). It prints her address. The little light on the Pico turns on when she's on Wi-Fi.
8. Open http://belfy.local (or the address) in a browser for test buttons.

The code compiles cleanly on the Pico board package 6.5.0. It first ran on the real Pico on Dec 22, 2026, with one distance sensor and the buzzer. The motors, battery and second sensor haven't been tried yet, so expect to tune it.

## Run the brain (laptop)

```
cd hardware/prototype-1/laptop
python -m pip install -r requirements.txt
python belfy_remote.py
```

If the window says "Mic off", run the middle line again, then start her again.

A small window opens. Say "Hey Belfy" loudly or clap: she chirps and wiggles. Hold w/a/s/d to drive, r to wander on her own for a minute, space to STOP. Today the laptop reacts to any loud call, not the exact words. Real word spotting comes later.

Each time you start it, she gets a new file in `laptop/flights`. It holds the time, how far the wall is, her battery number, her flap power and every button you press. Open it in Excel after you close the window. No sound is saved, and the files stay on your computer.

## Try her trained brain

```
sim/.venv/Scripts/python.exe hardware/prototype-1/laptop/sim_brain.py --one-eye
```

Run it from the main folder, with the Python that trains her in the sim. Every 0.3 seconds she reads her two sensors and picks a move, and the window shows them and what her board says it's doing. Hold a hand in front of a sensor and watch her change her mind.

`--one-eye` is for today, with only the front sensor on her. Leave it off once both sensors are on. Two sensors without their SHUT wires look like one, and then her front distance is wrong. Without `--one-eye` she stays put and tells you to check those wires.

The real flaps stay off until you add `--flaps`. Try that on the bench first, with the balloon off. Space, STOP or closing the window stops her. After 60 seconds of flying she rests for about 6 seconds, then **flaps again by herself**, so press STOP before you touch her. If either sensor stops answering, she stays stopped until both are back. Close `belfy_remote.py` first, so two programs don't boss her around.

She's careful, but she isn't a good explorer yet. In 200 practice trips with no furniture she never hit anything hard, but she saw 7.6 square meters a trip. Her goal was 9.1, and random moves got 6.1. This brain has never flown the real Belfy.

## Send her a fish

```
python hardware/prototype-1/laptop/fish.py --wifi
```

1. Turn Belfy on. She needs to be on the same Wi-Fi as this computer.
2. Run the line above. If Windows asks, let Python use your private network.
3. Open the address it prints on your phone.
4. Type a name and tap the fish. She chirps when it lands.

If she doesn't answer, the page says so. Leave out `--wifi` and only this computer can open the page. If `belfy.local` isn't found, add `--ip` and the address she printed when she woke up. We've tried this with the pretend Belfy only, not the real one yet.

![The phone page with a fish swimming to Belfy](laptop/fish.png)

## Bench test (balloon off)

1. **Motors:** hold `w` in `belfy_remote.py`. One press of "forward" on her web page only gives about one flap (worked out from her code). Every flap should push back fast and come back slowly. If one pushes the wrong way, flip its sign in `SERVO_DIR`. With the January program the motors go limp 1 second after they stop, so look right when a flap stops. If it isn't straight then, change its `SERVO_CENTER_US`.
2. **Sensors:** move your hand in front of each one. The numbers in the window should drop.
3. **Voice:** clap near the laptop. She should chirp and wiggle.
4. **Safety:** hold w, then let go. The flaps should stop within about 1 second.

## How the flaps make thrust

Flapping evenly back and forth goes nowhere. So each flap pushes back fast (35% of the time) and returns slowly (65%). Turning works like a rowing boat: one side pushes harder. Reverse just swaps the fast and slow halves.

## Flight day

- Use the [one page checklist](PARTS-DAY.md#flight-day-on-one-page) before every flight.
- A person holds her sewing thread on every flight. Never drive her at a wall by hand.
- Film every flight. Write down battery time, how fast she turns and how close she gets to walls.
