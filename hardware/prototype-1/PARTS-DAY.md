# Parts day: from the boxes to filming her 3 goals

Go in order, one step at a time. If a step doesn't do what it says, stop there and tell Claude. [wiring.md](wiring.md) shows every wire.

**She starts small:** 2 side flaps and the front sensor. Two more flaps and sensor 2 wait until the 3 goals are filmed.

**(W)** means worked out or guessed. Nobody has measured it on her. She has never flown.

**Stay safe**

- Charge only Adafruit batteries on the Adafruit charger, on bare tile, and stay with it. Don't solder its 500 mA jumper. This battery takes 400 mA at most.
- Puffy, dented, hot or smelly battery? Unplug it, take it outside and don't use it again.
- Unplug the battery itself before you solder, tape a part on or plug in USB. Switch OFF isn't enough.
- Keep fingers, hair and faces away from the flaps. Loud sounds make them move, even right after STOP. Switch her OFF before you touch them.
- Never fly over people or pets, or near vents, fans, heaters or candles.

**Numbers.** Write each one on paper. Then paste `HARDWARE UPDATE` and your list to Claude. Names like `lift_g` say where each one goes.

**Before part 9:** the January board program and the laptop fix are both in this folder now. Her page says `version` 2026-12-30 when she has the new one. They've only passed pretend tests, so try both on the bench in part 7 first. The older board program turns back too late with one sensor, and it can fly with no front sensor at all.

## 1. Check what came

1. **Open the boxes and find each part in this table.**

| Part | What to look for | Good to know |
|---|---|---|
| Booster, first choice | Pololu **U1V11F5**. Names on the back: VIN, GND, VOUT, SHDN | Limits itself to about 1.5 A. SHDN stays empty |
| Booster, backup | Adafruit **MiniBoost** 5V. The seller calls its holes IN, GND and OUT, plus an enable hole | Makes 5.2 V. It can pull more, so jammed motors may make the battery shut off (W). Enable stays empty |
| Motors, first choice | FEETECH **FS0307**, 4.4 g each | You need 2 now |
| Motors, backup | TowerPro **SG92R**, 9 g each | Use 2, never 4. They add about 9 g, so the balloon has to lift 58 g or more (W) |
| Balloon, first choice | **36 inch round** foil | An oval one is too weak (W) |
| Balloon, plan B | Your **two 28 inch round** ones | Free. Read [plan B](#plan-b-two-28-inch-balloons) first |
| 2 batteries, 1 charger | Adafruit, 400 mAh, 3.7 V | Another brand can have plus and minus swapped |
| 2 battery plug cables | A plug on one end, 2 bare wires on the other | One is for the plug. The other gives you short thick wire |
| Diode | **1N5817, 1N5818 or 1N5819**, with a stripe on one end | No diode, no power |
| 2 resistors | 100k, **1 percent**. 5 bands: brown, black, black, orange, brown | Gold at the end means 5 percent. Then her battery number can be 0.2 V off (W) |
| Capacitor | 220 uF, 10 V or more | The striped side is minus |
| Meter | DC volts, ohms, a beep, a diode sign, a 10 A socket | No meter, no power |

Also: 4 push switches, thin wire, clear film, thin rods, index cards, Kapton tape, heat shrink, clay, **sewing thread**, printer paper, a 0.01 g scale, and a wood or plastic stick.

2. **Write down which booster, motors and balloon you got.** Two kinds of motor? Use 2 of the same kind. Both boosters? Use the U1V11F5. Something else? Stop and send Claude a photo.
3. **Put sensor 2 and the extra motors away.**
4. **Charge a battery.** Red light, then green when it's full. That takes 4 hours or more (W).
5. **No 36 inch balloon and helium store by Wednesday 30 December?** Go with plan B.

## 2. Make and weigh

6. **Cut the plugs off 2 motors.** Leave the wires long. They should be orange, red and brown. Other colors? Stop and look that motor up.
7. **Make 2 [flaps](shopping-list.md#the-flaps).** Each is 1 g or less.
8. **Cut 2 [motor cards](shopping-list.md#a-card-under-each-motor).**
9. **Cut the thin wires.** These fit a 36 inch balloon and have 5 cm to spare (W).

| Thin wire | How many | How long |
|---|---|---|
| Booster to Pico | 2 | 103 cm |
| Right motor to booster | 2 | 46 cm |
| Left motor to booster | 2 | 64 cm |
| Pico to each motor | 2 | 62 cm |
| Front sensor's SHUT to Pico | 1 | Same as the sensor's other 4 wires |
| Diode to resistor A | 1 | 3 cm |

10. **Set the meter to beep and touch a push switch's 2 legs.** It beeps when ON and is quiet when OFF. More than 2 legs? Find the 2 that do this.
11. **Set the meter to ohms and touch its leads together.** Write the number down.
12. **Touch the switch's 2 legs again, switch ON.** It reads within 0.5 ohms of step 11.
13. **Do 10 to 12 for all 4 switches.** Use the lowest one. None pass? Get one that says 1 A or more.

Weigh each row. The grams are (W) or from the seller.

| # | Weigh | This build, 2 flaps | 4 flaps, later | Write it in |
|---|---|---|---|---|
| 14 | The battery | 8.2 g | 8.2 g | `part_battery_g` |
| 15 | The motors and their cards | 9.8 to 11 g | 19.6 to 22 g | `part_flap_motors_g` |
| 16 | The booster | 0.7 to 1 g | 0.7 to 1 g | `part_booster_g` |
| 17 | Switch, capacitor, diode and 2 resistors | 1.3 to 2 g | 1.3 to 2 g | `part_switch_capacitor_resistors_g` |
| 18 | The flaps | 1.5 to 2 g | 3 to 4 g | `part_flaps_g` |
| 19 | All the wires and the plug cable | 6 to 9 g | 8 to 11 g | `part_wire_g` |

20. **Weigh a roll of tape.** Write it on paper for step 76. Too heavy for the scale? Weigh each piece you use.

Her Pico, buzzer and front sensor are already weighed: 6.8 g, `part_pico_buzzer_sensor1_g`. Tell Claude that sensor 2 and the turn sensor stay off, so `part_sensor2_g` and `part_turn_sensor_g` don't count yet.

## 3. Weigh the lift

21. **Measure the flat, empty balloon across.** That's `balloon_diameter_in`. How many balloons you use is `balloon_count`.
22. **Call the store.** Ask: will you fill a balloon I bring, and what percent helium is it? You want 95 or more. No throwaway tanks.
23. **Have it filled, then wait 1 hour indoors.** It's firm and pulls up.
24. **Turn off the heat, AC and fans.**
25. **Hang a paper cup under its middle and add coins** ([picture](progress/2026-12-22-sensor-and-balloons/diagrams/balloon-weight-test.png)). Stop when it hovers for 10 seconds.
26. **Weigh the cup, coins, string and tape together.** That's `lift_g`.
27. **Find your number (W).**

| It lifts | Do this |
|---|---|
| Under 48 g | Stop. The helium is weak or the balloon is too small. Try another store |
| 48 to 63 g | Build with 2 flaps. With 9 g motors you need 58 or more |
| 64 g or more | Still build with 2 flaps. There's room for 4 after the goals are filmed |

**48 to 53 g is tight, and so is 58 to 62 with 9 g motors.** Before you solder, add up steps 14 to 19, plus 6.8 g. Your lift has to be 7 g or more above that, for solder, tape and clay (W). Less? Stop and tell Claude both numbers.

## 4. Solder

Battery and USB unplugged the whole time. Slide the heat shrink on before you solder. A good joint is shiny and holds a soft tug. **Thick** means wire from the plug cables, 15 cm at most for each piece. Battery, switch and booster sit side by side at her back, because long thin wire eats her power.

**The booster's holes are tiny and close together.** Only what rows 33 to 35 say goes in them. Every later wire goes on one of the capacitor's 2 legs, so leave 1 cm or more of each leg showing above the booster. Nothing may touch the pin next to it.

28. **Hold the battery's plug next to the cable's plug. Don't push them together.** The battery's plus wire is the red one. Find the cable wire that would meet it.
29. **Put tape on that cable wire.** It's the **plus** wire. The other one is **minus**. The colors on the cable don't count.

| # | Solder this | To |
|---|---|---|
| 30 | A thin wire from the front sensor's SHUT | Hole 9 |
| 31 | The cable's plus wire, thick, cut to 15 cm | One leg of the switch |
| 32 | 10 cm of thick wire, cut from the other cable | The switch's other leg |
| 33 | That wire's free end, twisted with a 103 cm thin wire | Booster VIN (IN on the MiniBoost) |
| 34 | The cable's minus wire, thick, cut to 15 cm, together with the capacitor's **striped** leg. Backward, it can pop | Booster GND |
| 35 | The capacitor's long leg | Booster VOUT (OUT on the MiniBoost) |
| 36 | The other 103 cm thin wire | The capacitor's striped leg |
| 37 | That wire's free end, twisted with one leg of resistor B | Hole 38 |
| 38 | Resistor B's free leg, twisted with one leg of resistor A | Hole 31 |
| 39 | The diode's **striped** end | Hole 39 |
| 40 | The free end of the thin wire from booster VIN, twisted with the 3 cm wire | The diode's plain end |

41. **Twist resistor A's free leg onto the 3 cm wire and wrap it in Kapton tape. Don't solder it yet.** You'll take it off in step 66.
42. **Cover the back of every board and every joint with heat shrink or Kapton tape, except the ones you still have to measure.** Leave these bare until step 70: the booster's 3 used holes, the capacitor's legs, the switch's 2 legs and the front of the Pico's holes. Tape the booster and the switch to an index card so their bare metal stays apart and touches nothing.

## 5. Check before any power

Battery out, USB out. Stop at the first wrong answer and find out why.

43. **Set the meter to beep. Touch holes 39 and 38.** No steady beep. One short blip is fine.
44. **Touch holes 36 and 38.** No steady beep.
45. **Touch booster VIN and GND.** No steady beep.
46. **Touch booster VOUT and GND.** No steady beep.
47. **Leave the switch OFF. Set the meter to the diode sign. Put red on booster VIN, black on hole 39.** It reads 0.1 to 0.4.
48. **Swap the 2 leads.** It reads OL or a lot higher. If 47 and 48 are the other way round, the diode is backward. Turn it around first.
49. **Set the meter to ohms, switch ON. Touch one lead inside the plus side of the cable's plug and one to booster VIN.** It reads within 0.5 ohms of step 11 (W). More means a bad joint or thin wire.
50. **Turn the switch OFF.**

## 6. First power

51. **Check that the red meter lead is in the volts socket, not 10A.** Volts with the lead in 10A shorts the battery. It can burn you.
52. **Plug in the battery, switch still OFF.** Nothing happens. If anything gets warm, unplug.
53. **Set the meter to DC volts. Put red on the switch leg that goes to the plug, black on booster GND.** 3.7 to 4.2 V, and at least 4.1 fresh off the charger. **A minus sign means plus and minus are swapped.** Unplug and swap the 2 cable wires. The booster dies if you switch it ON like that.
54. **Turn the switch ON.** 3 chirps and a steady green light in about 15 seconds. No light means no Wi-Fi. Hot, smelly or silent? Switch OFF and unplug.
55. **Measure booster VOUT and GND.** 4.8 to 5.3 V. Write it down. No motors until this is right.
56. **Measure holes 39 and 38.** 0.1 to 0.4 V less than the battery (W).
57. **Open `http://belfy.local` in a browser and compare `battery_v` with the meter on booster VIN and GND.** They're within 0.05 V. More? Don't fly. Tell Claude both numbers, because her low battery stop uses `battery_v`. Page not found? Don't plug in USB now. Get her address in step 60. After step 61, with USB out, plug the battery in, switch ON and do this step. From here on, `ADDRESS` means `belfy.local` or that address.
58. **Switch OFF and unplug the battery itself.** Now USB is safe.
59. **Measure booster VOUT and GND and wait until it's under 1 V.** The capacitor can take a few minutes to empty (W). Then plug in USB and keep measuring. It stays under 1 V (W). If it climbs, the diode lets USB through. Unplug and tell Claude.
60. **[Load the January board program](README.md#load-the-body-code-arduino-ide).** Only use it on the bench until part 7 goes well. The Serial Monitor shows her address when she starts. Her page shows `version`. Check that it matches the `PROGRAM_VERSION` line in the program you loaded.
61. **Unplug USB.** Wait 5 seconds.

## 7. Motors, one at a time, on the bench

No balloon here. Keep 1 m clear in front of her sensor, or she backs up on her own.

62. **Add the left motor, then the right one.** Do this whole list for the left motor before you start the right one.
    1. Close the Belfy window if it's open. Switch OFF and unplug the battery.
    2. Make each motor wire longer with a thin wire. Mark both ends with tape, because thin wire is all one color. Then solder orange to hole 14 for the left motor, hole 15 for the right one.
    3. Solder red to the capacitor's long leg, not into the booster.
    4. Solder brown to the capacitor's striped leg.
    5. Set the meter to beep and touch the capacitor's 2 legs. No steady beep.
    6. Cover the joints on the motor's wires and the back of its Pico hole. The capacitor's legs stay bare until step 70.
    7. Tape the motor to a box, shaft DOWN. Mark which way her nose points.
    8. Plug in the battery and switch ON. The shaft goes to its middle. Hot, or keeps buzzing? Switch OFF.
    9. Switch OFF. Push the flap on, pointing straight out to her side, and don't turn the shaft. Hands away, then switch ON.
    10. Start [belfy_remote.py](README.md#run-the-brain-laptop) with `--ip ADDRESS`. Her numbers show up.
    11. Hold `w` for 3 seconds. The flap swings fast toward her back and slowly forward. Wrong way? Switch OFF and **unplug the battery**. Flip its sign in [`SERVO_DIR`](README.md#bench-test-balloon-off), [load the program again](README.md#load-the-body-code-arduino-ide), unplug USB, and try again.
    12. Let go. It stops in about 1 second, straight out. Crooked? Switch OFF, pull the flap off and turn it a notch.
63. **Hold a hand 30 cm from the front sensor.** `front` drops to about 300. Stuck at 9999? Check SHUT in hole 9, then switch OFF and ON.
64. **Open her page and put it beside the Belfy window. Click the Belfy window, then hold `w` for 10 seconds with both flaps on.** Keys only work while that window is in front. On her page, `uptime_s` keeps growing and `battery_v` drops 0.3 V at most (W). If `uptime_s` jumps back to 0, she ran out of power. Make the thick wires shorter.

Now 4 checks for things that can go wrong. One person holds `w`, the other keeps a finger on the switch.

65. **Short jam.** Hold `w` and block one flap with a folded card for 1 second. Never both flaps, and never longer, because a stuck motor can break.
    - `uptime_s` keeps growing and the flap moves again. Do the other flap the same way.
    - Still stuck or hot? Switch OFF. STOP may not free a jammed motor.
    - Then press space, wait 2 seconds and gently nudge the flap with the card. With the January program it should move easily. Stiff? Tell Claude, because then only the switch frees a jam.
66. **Battery check wire pulled.** Switch OFF. Take the tape off resistor A's twisted joint and untwist it until the leg only rests on the 3 cm wire in a small hook. Tape that wire down so it can't swing. It's battery plus, so it must not touch anything. Switch ON and hold `w`, then lift resistor A's leg off with the wood or plastic stick.
    - Her flaps stop and stay stopped. Then she's safe if that wire ever breaks (W, only with the January program).
    - They keep going? Her low battery stop is off. Don't fly with that program.
67. **Switch OFF, unplug, solder resistor A's leg back on and cover it.** With USB out, plug the battery in, switch ON and do step 57 again.
68. **USB with no battery.** Battery unplugged, USB in. Press `h`. She chirps and the flaps stay still. If they move, unplug and check the diode. Unplug USB when you're done.
69. **Amps, if your meter has a 10A socket.** Do these in order.
    1. Switch OFF. Battery plugged in.
    2. Move the red lead to the **10A** socket and turn the dial to 10A. **In this socket the meter is like a bare wire. Never touch it to the battery, or to a plus and a minus.**
    3. Hold one lead on each of the switch's 2 legs. She starts up through the meter.
    4. Resting is about 0.1 to 0.2 A (W).
    5. Hold `w`. With 2 flaps it's about 0.3 A (W). Over 0.6 is more than the battery may give for long. Stop and tell Claude.
    6. Take the leads off and put the red lead back in the **volts** socket right away.
70. **Cover the last bare joints with Kapton tape.** Switch OFF, battery and USB unplugged. Wrap booster VIN, each switch leg and the front of the Pico's holes. Set the meter to beep and touch the capacitor's 2 legs: no steady beep. Then wrap each leg by itself, and the back of the booster. No bare metal can touch the foil.
71. **Plug in the battery, switch ON and say "Hey Belfy" loudly.** She chirps and wiggles. If the window says "Mic off", do [the install line](README.md#run-the-brain-laptop).

Tell Claude that her flaps are on: `flap_motors_present`.

## 8. Tape and trim

You need 2 people from here on.

72. **Unplug the battery and weigh everything that flies, all together.** No tape yet, so it should be 46 g or less with small motors, or 55 g with 9 g ones (W).
73. **Take that away from your lift number.** You need 5 g or more left for tape and clay (W). Less? Don't tape. Tell Claude both numbers.
74. **Draw a ring 5 cm under the seam.** Mark her nose. Halfway round is 107 cm on a 36 inch balloon (W).
75. **Tape each part on its spot, motors on their cards, shafts DOWN.** Leave a small wire loop at each motor. No bare metal on the foil.

| Pico and front sensor | Side motors | Booster and capacitor | Switch | Battery |
|---|---|---|---|---|
| 0 cm, her nose | 57 cm, one each side (W) | 98 cm right | 102 cm right | 107 cm, her back |

76. **Weigh the tape roll again.** What's gone is `part_tape_g`.
77. **Tape 2 m of sewing thread under her belly.** A person holds the other end, loose, on **every** flight. Never cotton string: when it hangs loose, it pulls harder than her 2 flaps push (W).
78. **Hold her and press clay under her belly, a bit in front of the middle.** Slide it toward the high side until she's level.
79. **Let go for 10 seconds, thread in hand.** She hovers or sinks slowly. If she rises, add a crumb. If she drops, take one off.
80. **Cut 10 strips of printer paper, 1 x 6 cm.** One weighs about 0.05 g (W).
81. **Hold her with her lowest part 1.5 m up. Let go softly, flaps off, and time her to the floor.**
82. **Fix the trim with strips.** Under 40 seconds: she's too heavy, so take off a strip, or a tiny crumb of clay if she has no strips. She rises or stays up: add a strip. Cut a strip in half for the last bit.
83. **Do 81 and 82 again until she takes 40 seconds or more and still comes down.** Do this before every flight. In a room 1 C warmer she lifts about 0.4 g less and sinks. 1 C cooler, she rises (W).

Tell Claude that she's on her balloon: `balloons_present`.

## 9. Fly and film

Never drive her at a wall by hand. She turns from walls by herself, or it doesn't count.

With the January program she stops by herself after 60 seconds of flapping. That's normal. Let her rest 5 seconds or more, then go again.

**Click the Belfy window before each flight and leave it in front.** Space only stops her while it's in front.

84. **Get the room still, then wake her up.** One room, doors shut, heat, AC and fans off, pets out. Plug in the battery, switch ON and start the Belfy window. Tick every box on the [flight day page](#flight-day-on-one-page).
85. **Clear 2.5 m in front of her and 2 m behind her.** She can't see behind her, and she backs up.
86. **Point her at open space, thread in hand. Hold `w` for 2 seconds, then let go.** Nose first, and the flaps stop. If she goes backward or spins, press space and go back to step 62.
87. **Press `r` once. After 10 seconds, press space.** With an older laptop program, a held key can beat the STOP button, so use the one in this folder.

Film with the phone on a stand, one shot, no cuts, with her numbers in view. A tight thread is a miss. Keep every try, also the bad ones.

88. **Film goal 1, she floats.** Do step 81 three times in a row, tape marks behind her. Pass: she never rises and takes 20 seconds or more each time. You trimmed for 40, because goal 2 needs it.
89. **Film her going backward.** Thread in hand, tape marks on the floor. Hold `s` for 30 seconds. She goes tail first and doesn't spin. The thread holder stops her before she reaches anything. Wrong way or spinning? Tell Claude before you film goal 2.
90. **Film goal 2, she flies by herself.** Let go as high as the thread holder can reach, 2 m or more, so she doesn't land first (W). 5 pairs of 30 seconds from the same spot: one with `r` and hands off, one with flaps off. Press space at 30 seconds. Pass: with flaps she gets further nose first in 4 of 5 pairs, and 30 cm further on average.
91. **Film goal 2, she backs away from a wall.** Use the box below, after you pick.
92. **Film goal 3, she answers.** She floats and you stand 2 m from the laptop. Call "Hey Belfy" 10 times, 10 seconds apart. She sinks while you call, so after every 3 calls a person lifts her back to 1.5 m or higher, from behind, hands on the balloon only. Keep the camera running. Pass: a chirp and a wiggle within 2 seconds, 9 of 10 times.
93. **Talk normally for 5 minutes and count each wrong answer.** She answers any loud sound today, so tell that number with the video.

> **The wall test. WAITING FOR JOHN'S PICK.** Don't film it before you say yes to these words, and only with the January program.
>
> Bare wall, nose at it. Start at 120 cm, let go 2 m up or higher (W). Press `r` once. `front` goes under 900. Then, at some moment inside 60 seconds, she's 10 cm further than her closest. No touching. 4 of 5 must pass, with one flaps off try beside each. If the air alone does the same, that try is a miss. Then 5 more tries from 40 cm: she has to get 10 cm further than she started. 4 of 5 here too. If she lands before she passes, that try is a miss.
>
> Say on the video: "We changed this test. She turns back at 90 cm because she has one sensor and stops slowly."

## Plan B: two 28 inch balloons

They're free, and their lift is measured: 26.0 and 26.3 g on 22 December, 52.3 g together. They leak, so do part 3 again with both. Use 2 small motors. Two 9 g motors are too heavy for them (W).

**Not worked out yet for two balloons. Ask Claude before you tape anything:**

- side by side or one on top of the other, and how to join them
- where each part, the clay and the thread go. The cm numbers in steps 9, 74 and 75 are only for one 36 inch balloon
- if the flaps have room to swing
- how fast she flies, how she turns and how far she backs up

You can still do parts 1 to 7 on the bench. In step 9, cut every thin wire to 120 cm. You'll shorten them later.

## After the goals are filmed

Only with 64 g of lift or more (W), battery unplugged:

- **Two more flaps.** Unplug first, then holes 16 (back left) and 17 (back right). All 4 motors move: front ones 30 cm from her nose, back ones 77 cm (W).
- **Sensor 2.** Holes 6, 7 and 36 are full, so join its SDA, SCL and 3V3 onto the front sensor's same wires. SHUT goes to hole 10 and GND to hole 13. Never use 39 or 40, they're too strong. Tape it 16.7 cm to her left, so `sensor2_left_deg` is 28. Anywhere else it's cm x 1.68, and never past 18 cm. It turns the one sensor 90 cm rule off, so ask Claude first.

## Flight day, on one page

Copy this onto paper. Tick every box before each flight. One empty box means no flight.

**Battery**
- [ ] Full, cool, flat and not puffy
- [ ] Red meter lead in the volts socket
- [ ] Phone timer set: swap the battery after 10 minutes of flapping (W)

**Room**
- [ ] One room, doors shut, heat, AC and fans off
- [ ] No people or pets under her, no candles or heaters
- [ ] 2 m clear behind her, and 2.5 m in front unless it's the wall test

**Her**
- [ ] Every part, wire and strip is taped tight, no bare metal on the foil
- [ ] Flaps straight out, nothing in their way
- [ ] January board program on her, laptop fix on the laptop
- [ ] Switch ON: 3 chirps and a steady green light
- [ ] `battery` says 3.8 V or more (W)
- [ ] Hand 30 cm from her nose: `front` says about 300
- [ ] Hold `w`, then press space: the flaps stop in about 1 second

**Trim**
- [ ] 1.5 m to the floor takes 40 seconds or more, and she never rises
- [ ] My time today: ______ seconds

**People**
- [ ] One person holds the sewing thread, loose
- [ ] One person sits at the laptop, a finger on space
- [ ] The Belfy window is in front. Click it, or space won't stop her
- [ ] Clap once. The black text window says `Heard you!`
- [ ] The camera is running

**Stop when** she rises, the thread pulls tight, a flap sticks, she smells or gets hot, or her flaps quit before 60 seconds. Press space, catch her, switch OFF, unplug the battery. Stopping at 60 seconds is normal: let her rest 5 seconds, then go again.

**Before you close the Belfy window,** wait until it says `mode: idle`.

**After:** what passed ______ what missed ______ battery ______ V
