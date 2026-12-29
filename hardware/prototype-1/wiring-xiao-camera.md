# Later option: camera on her body (XIAO ESP32-S3 Sense)

Not used for the first flights. On Dec 21 we moved the brain to the laptop and use the Pico 2 W on her body instead (see wiring.md). Keep this for when we add a camera.

Every pin below is checked against Seeed's pin page. The camera, mic and SD card on the Sense board use their own hidden pins, so all 11 side pins (D0 to D10) are ours.

## Pin by pin

| XIAO pin | GPIO | Goes to | Why this pin |
|---|---|---|---|
| D0 | 1 | Servo 1 signal, front left flap | Plain output |
| D1 | 2 | Servo 2 signal, front right flap | Plain output |
| D8 | 7 | Servo 3 signal, rear left flap | Free because we don't use the SD card |
| D9 | 8 | Servo 4 signal, rear right flap | Free because we don't use the SD card |
| D4 | 5 | SDA on all ToF sensors | The XIAO's I2C pin |
| D5 | 6 | SCL on all ToF sensors | The XIAO's I2C pin |
| D3 | 4 | XSHUT, left ToF | Turns that sensor on and off at boot |
| D10 | 9 | XSHUT, center ToF | Same |
| D7 | 44 | XSHUT, right ToF | Same |
| D2 | 3 | Battery check (optional) | Needs a pin that can read voltage |
| D6 | 43 | Piezo buzzer (+ leg), other leg to GND | Chirps "I heard you". It may click once at boot, which is fine for a buzzer but would twitch a servo |
| 3V3 | | VIN on all ToF sensors | They draw about 20 mA each |
| GND | | Every ground | One shared ground |
| BAT+ / BAT- pads (underside) | | LiPo, through the switch | The XIAO's own charger and power from here |

Rules:

- **No SD card** in the Sense slot. D8 and D9 share wires with it.
- **XSHUT is never driven high.** The firmware pulls it low to switch a sensor off and lets go to switch it on (the sensor board's own pull-up does it). This works on Pololu, Adafruit and SparkFun boards.
- **The camera's I2C is separate** (GPIO 39 and 40, port 1), so the ToF sensors on D4/D5 (port 0) don't fight it. I checked this against the board package's settings.
- Two ToF sensors instead of three? Leave the right one off. The firmware says "ToF 2 not found" and keeps going.

## Power: two rails, one battery

```
                 +-- XIAO BAT+ pad --> XIAO (3.3 V for itself, camera, mic, ToF)
LiPo 1S 400mAh --+
  (switch)       +-- Matek 1S-to-5V boost --> 5 V rail --> 4 servo red wires
                                                 |
                                          220 uF cap to GND (about 1 g, optional)
All grounds (LiPo -, XIAO GND, boost GND, servo brown wires, ToF GND) join at one point.
```

Why two rails: the servos pull short spikes. On their own 5 V rail they can't drag the XIAO's power down and reset it, which was the whole point of the boost. The XIAO runs straight off the battery through its own regulator and BAT pads.

**Check your servos before you buy.** Some 3.7 g servos are made for 5 V (4.8 to 6 V, like Pololu's). Some are made only for 1 cell (3.7 to 4.2 V) and 5 V can burn them. If yours are 1 cell only, skip the boost, wire their red wires to the battery after the switch, and add the 220 uF cap. That also saves 2 g and about $9.

**Battery check (optional, 0.2 g):** two 100k resistors in series from battery + to GND, middle point to D2. The firmware reads it, doubles it, and stops flapping below 3.45 V. Without it, set a phone timer (about 20 minutes a flight at first).

## Wire runs on the balloon

- Use 30 AWG silicone wire, twisted pairs where you can (signal with ground).
- Servo leads: front servos are about 15 cm from the nose, rear ones about 45 cm. Cut the servo leads short and splice, every cm of wire is weight.
- Tape wires flat on the ring 5 cm below the seam. Leave a small loop at each servo so a flap kick doesn't pull a joint.
- Heat shrink every splice. No hot glue on the foil, it melts Mylar.

## Charging (Prototype 1)

Unplug the battery and charge it on the desk, like the briefing says. When we build the pogo-pin dock later, the simplest way is: dock pins carry 5 V, through a Schottky diode (Seeed asks for one), into the XIAO's 5V pin. The XIAO's own charger then fills the battery. It is slow (Seeed lists 50 mA, so about 8 hours for 400 mAh), but it needs no charger board on Belfy at all. A TP4056 on the desk charging the battery straight through the pins is faster, but it charges while the XIAO is still drawing power, which confuses the "full" signal. Decide that at the dock step.
