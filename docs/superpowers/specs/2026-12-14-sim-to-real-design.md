# From practice room to a real floating Belfy (design, 14 Dec 2026)

Ticket HB-90 (asked for as HB-88; the board already used HB-88). This is step 6 of the 14 Dec handoff, "road to hardware", written down before anything gets built.

## Why
Today Belfy learns in a Python room (`sim/python/belfy_env.py`) and her brain flies her in the Godot twin (`sim/godot`). My goal: Belfy learns by herself with reinforcement learning in the sim, reads how a person feels, charges herself and moves through different rooms. Then the same trained brain flies a real floating robot in my home. Real air, real sensors and a real chip are messier than the practice room. This spec lists every gap I know of, with a real number and a source for each, so I fix the right ones first and skip the rest.

This road starts after the open sim work in the handoff (the path map fix, lessons 2 and 3, never-forget). It does not jump that queue.

## 1. The loop

```
+--------------+   trains    +-----------+   brain.json   +--------------+
|  Python sim  | ----------> |   Brain   | -------------> |  Godot twin  |
| belfy_env.py |   (PPO)     | 21-64-64-5|                | 3D, see it,  |
| fast, 2D     |             |  tanh MLP |                | test it      |
+--------------+             +-----------+                +--------------+
       ^                           |                             |
       |                           | same weights, plain C loops | picks match?
       |                           v                             v
       |                     +-----------------------------------------+
       |                     |               Real Belfy                |
       |                     | helium body + small fans, 8 ToF feelers,|
       |                     | IMU, chip runs the brain; speed cap and |
       |                     | walls-stop live in plain code, not brain|
       |                     +-----------------------------------------+
       |                                        |
       +---------- real numbers (thrust, drag, sensor noise, delay) ---+
```

The arrow back up matters most: every real test sends measured numbers back into the sim, and she retrains on them.

## 2. Gap table
Sim values are from `sim/python/belfy_env.py` and `sim/godot/belfy.gd` today. "Real" is what the parts and papers say. Numbers I worked out myself are marked "my math".

| What | Sim now | Real | What to change | Source |
|---|---|---|---|---|
| Body size and lift | `RADIUS` 0.15 m, a 0.30 m ball. That holds about 14 L, so about 14 g of helium lift (my math) | Helium lifts about 1 g per liter (about 1.07 g/L before the skin and string). A 0.50 m ball holds 65 L (about 65 g), a 0.60 m ball 113 L (about 113 g), a 0.70 m ball 180 L (about 180 g) (my math) | 14 g can't carry a board, 8 sensors, fans and a battery. Pick the body from a weight list that includes the envelope skin (target 0.55 to 0.65 m wide), then set `RADIUS` to match and retrain | https://howthingsfly.si.edu/ask-an-explainer/what-equation-find-how-much-helium-you-have-have-displace-certain-amount-weight and https://en.wikipedia.org/wiki/Lifting_gas |
| Weight of the electronics | Not in the sim | A whole tiny flying computer (Crazyflie 2.1: board, IMU, 4 motors, battery) weighs 29 g and can carry 15 g more. One real indoor blimp of 0.3 m3 (300 L) had only 93 g of lift left after its own skin | Keep a weight list for the test balloon; the lift must beat it by 20 percent | https://www.bitcraze.io/documentation/hardware/crazyflie_2_1/crazyflie_2_1-datasheet.pdf and https://ias.uwe.ac.uk/People%20Pages/j-welsby/blimp_envelope.htm |
| Top speed | `MAX_SPEED` 0.5 m/s | Indoor blimps are slow on purpose (I found no exact figure, so I measure mine). Home air drafts: 0.2 m/s is the comfort line in ASHRAE 55, and 0.15 m/s is the draft limit below 22.5 C | Lower the cap to what the test balloon really does (likely about 0.3 m/s). Drafts of 0.1 to 0.2 m/s are a big share of that, so she must learn to fight them | https://en.wikipedia.org/wiki/ASHRAE_55 and https://homepages.inf.ed.ac.uk/rbf/PAPERS/VisualControlBlimp.pdf |
| Push, drag and heaviness | `THRUST` 0.6 m/s2, `DRAG` 1.0 per s, no mass at all | A body in air also has to shove the air around it. For a ball that extra "added mass" is half the air it takes up, so a floating ball feels about 1.5 times as heavy to push as it weighs (my math from the source) | Measure thrust and coast-down on the test balloon, then set `THRUST` and `DRAG` from the log. Godot gets the same numbers | https://en.wikipedia.org/wiki/Added_mass |
| Turning | `TURN_RATE` 2.0 rad/s, instant | Small blimps with fans under the body swing like a pendulum when they turn or speed up | Measure the real turn rate; add a small sway in Godot first, the Python sim only if the brain fails because of it | https://par.nsf.gov/servlets/purl/10212076 |
| Height | None, the sim is flat (2D) | Helium leaks: a latex balloon sinks in about a couple of days, a foil one floats a week or two. Warm and cold air changes lift too | Keep the brain 2D. A plain-code height hold (a down-facing ToF and one up/down fan) keeps her level, like the speed cap | https://www.education.com/activity/article/do-mylar-balloons-last-longer-than-latex-balloons and https://www.bitcraze.io/products/flow-deck-v2/ |
| Feelers | 8 perfect thin rays, 2.0 m, every 0.1 s | A VL53L1X ToF sensor sees a 27 degree cone, out to about 4 m, up to 50 Hz. Error is a few mm to about 15 mm, and dark, shiny or glass things can give no reading. All 8 answer to the same wire address until you give each its own | Model each feeler as the nearest hit inside a 27 degree cone, add noise and random "no reading" drops. Keep the 2.0 m cap at first | https://www.st.com/en/imaging-and-photonics-solutions/vl53l1x.html and https://ora.ox.ac.uk/objects/uuid:e18c43e0-042c-4b46-a0c0-bb3e2e07497e/files/sf7623f83g |
| Where she is | Exact x and y (2 of her 21 numbers) | There is no GPS indoors. A small down-looking motion sensor (optical flow, with a height sensor) gives speed, but position worked out from it drifts over time, worse when she spins | Take exact x and y out of what she senses. Her speed comes from optical flow, with noise and slow drift | https://www.bitcraze.io/2023/11/go-with-the-flow-relative-positioning-with-the-flow-deck/ |
| Which way she faces | Exact heading | A BMI088 gyro drifts less than 2 degrees per hour. That is tiny over a 1 minute flight | Add a little heading noise and slow drift; no compass needed yet | https://www.bosch-sensortec.com/media/boschsensortec/downloads/product_flyer/bst-bmi088-fl000.pdf and https://community.bosch-sensortec.com/mems-sensors-forum-jrmujtaw/post/bmi088-bias-instability-and-alignment-errors-not-specified-in-the-datasheet-UswQwo3Gr0OwqxD |
| Where the nest is | Exact direction and distance to the nest | Needs a beacon on the dock the robot can find (an IR light or a printed tag), and a box can hide it. Brains that made it from sim to real drones were trained with sensor noise | Give the nest direction with noise, and sometimes "can't see it". Distance only when close | https://ar5iv.labs.arxiv.org/html/1903.04628 |
| Battery and charging | None: she never runs out, and the nest is just a spot | A tiny fan drone flies only 7 minutes on its battery. Floating blimps last much longer because helium does the lifting, but the battery still runs down | Add a battery that drains faster when she pushes, a battery level she senses, and a dock she must find and land on gently to charge | https://www.bitcraze.io/documentation/hardware/crazyflie_2_1/crazyflie_2_1-datasheet.pdf and https://par.nsf.gov/servlets/purl/10212076 |
| How a person feels | Her moods come from her mood code (`belfy_mood.gd` and `belfy_mood.py`), not from a real person | A small camera board can find faces on the chip (Espressif's ESP-WHO). Ready-made face models sort a face into 7 labels: angry, disgust, fear, happy, neutral, sad, surprise | The brain reads one simple emotion label (happy, sad, neutral, or no face). A ready-made camera model makes the label; RL never learns to read faces | https://github.com/espressif/esp-who and https://huggingface.co/datasets/DerrickUnleashed/FER-2013/blob/main/README.md |
| Walls | 4 numbers that assume a known 4 x 4 m room | My room is not 4 x 4 m and she won't know its size. Real robots only know what their sensors and drifting estimates tell them | Drop the 4 wall numbers; the feelers already see walls | https://www.bitcraze.io/2023/11/go-with-the-flow-relative-positioning-with-the-flow-deck/ |
| Delay | None: she senses, picks and moves in the same 0.1 s step | Drone sims that made it to real flight randomize 0 to 50 ms action delay and 0 to 20 ms sensor delay. A ToF reading takes 15 to 500 ms (the driver's default is 100 ms). A team flying a real plane found delay had a large effect on whether the sim brain worked | Each practice trip picks a delay of 0 or 1 step (0 or 100 ms) at random | https://arxiv.org/pdf/2606.08039 and https://arxiv.org/pdf/2111.04153 and https://www.st.com/resource/en/user_manual/um2510-a-guide-to-using-the-vl53l1x-ultra-lite-driver-stmicroelectronics.pdf |
| Air drafts | Still air | HVAC drafts around 0.1 to 0.2 m/s, changing over time | Add a slow random push each trip, up to 0.15 m/s | https://en.wikipedia.org/wiki/ASHRAE_55 |
| Brain size | 21-64-64-5 tanh: 5,893 numbers, about 24 KB (about 40 KB with the 4-look memory), run on my PC (my math) | An ESP32-S3 has 512 KB of SRAM, 2 cores at 240 MHz and vector math for small networks. A small network of about 1,800 numbers made about 20,000 picks a second on one | It already fits many times over. Port the same loops to C; no shrinking needed | https://www.espressif.com/en/products/socs/esp32-s3 and https://betterstack.com/community/guides/ai/esp32-s3-on-device-training/ |

## 3. Before hardware, later, and not yet

### Before hardware
The first six change what the brain learns, so they come before I spend money on the robot. If I skip them, the real Belfy gets a brain trained on senses she doesn't have. The last two don't change the brain: Godot lets me watch the new brain first, and the test balloon is a cheap measuring rig, not the robot.
- Rooms of many sizes and layouts (lesson 4, already next on the road), so she isn't stuck on one 4 x 4 m room.
- Honest senses: take out exact x and y, the 4 wall numbers and the exact nest vector. Keep only what the real parts can measure.
- Noise, delay and drift (lesson 6), using the numbers above.
- A battery that drains and a real dock she must find by herself to charge.
- One emotion label as an input, so she learns what to do when a person is happy or sad.
- Body size and speed from the lift math: about 0.6 m wide, top speed cut to about 0.3 m/s until I measure.
- Godot gains the same physics (heaviness, drafts, height hold, sensor cones), so I can watch the new brain before it flies for real.
- A first "test balloon" (tethered envelope, fans, sensors, no brain) to measure thrust, drag, turn rate and sensor noise. It is cheap and it feeds real numbers back.

### Can wait
- Picking the exact camera emotion model (any one that gives the label works; pick it in ticket 10).
- Helium top-ups and slow sinking over days (the height hold covers a single flight).
- Pendulum sway in the Python sim (only if the brain fails because of it).
- A compass (gyro drift is tiny over a 1 minute flight).

### Not needed yet (YAGNI)
- A 3D brain. Height is plain code; the brain stays flat.
- Maps or SLAM. She flies by feelers and a nest beacon.
- TensorFlow Lite, ONNX or squeezing the brain to 8-bit numbers. It already fits on the chip as plain loops.
- Training inside Godot (Godot RL Agents). Python trains fast enough.
- A wind tunnel or airflow simulation. One coast-down test gives the drag number.
- A custom circuit board. Off-the-shelf boards first.
- Teaching her to read faces with RL. A ready-made camera model gives the label; RL only learns what to do with it.
- All 7 emotion labels, or a voice. Happy, sad, neutral and no face are enough to start.

## 4. Tickets, in order
Each one is small: a check seen failing first, then passing. Gates stay the same (3 seeds, rooms 1000 to 1099), and old lessons must still pass.

1. **Rooms of many sizes (lesson 4):** practice rooms of many sizes and layouts, from about 3 x 3 m to 6 x 5 m, with more boxes. Proof: a test fails while every room is 4 x 4 m, then passes; she passes the lesson 3 gate on 100 held-out rooms of mixed sizes.
2. **Honest senses (lesson 6a):** she senses only what real parts measure: feelers, her own speed, heading, nest direction. Proof: a test fails while x and y, the 4 wall numbers or the exact nest vector are in the senses, then passes; the Godot sameness fixture still matches within 0.0001; lessons 1 to 4 pass their gates on the new senses.
3. **Noise, delay and drift (lesson 6b):** cone feelers with noise and drops, speed and heading drift, a 0 or 1 step delay, slow drafts, all from a seed. Proof: a test measures the noise from 10,000 seeded readings and it lands within 10 percent of the worst numbers in the table (feeler error 15 mm, heading drift 2 degrees per hour); a delayed trip acts one step late; the brain passes the lesson 3 gate with noise on and with noise off.
4. **Battery and dock (lesson 7):** a battery that drains faster when she pushes, a battery level she senses, and a dock (the nest, with a beacon) she must find by herself and land on gently to charge. Proof: a test fails until pushing drains more than idling and charging only happens on a gentle landing at the dock; starting at 20 percent battery she reaches the dock before it runs out in 95 of 100 held-out rooms, on all 3 seeds.
5. **Emotion label (lesson 8):** one emotion label as an input (happy, sad, neutral, or no face) from a pretend person in the room; sad means come close and float gently nearby, happy means a playful hello, no face means go on as usual. Proof: a test fails until the senses hold exactly 4 label slots and no face pixels; when the person is sad she ends within 0.5 m of them, slower than 0.2 m/s, in 90 of 100 held-out rooms.
6. **Match body size and speed:** `RADIUS` and `MAX_SPEED` set from the lift math and a first weight list guessed from datasheets, skin included (about 0.30 m radius, 0.3 m/s), in Python and Godot. Ticket 8 redoes the check with the real parts weighed. Proof: a test fails if envelope liters times 1.0 g is less than 1.2 times the weight list; the Python and Godot numbers match; the gates pass at the new size.
7. **Godot buoyancy and inertia:** Godot gets height, net lift, the extra air heaviness, drafts, a plain-code height hold and the cone feelers. Proof: a headless Godot test shows a coast-down from 0.3 m/s matching Python within 1 percent, and height staying within 5 cm for 60 s with drafts on.
8. **Test balloon, measured:** a tethered envelope with fans and sensors logs pushes, coasting, turns, ToF readings and battery use. Proof: a script fits `THRUST`, `DRAG` and the drain rate from the log; the lift check from ticket 6 passes again with the real parts weighed; the sim's coast-down matches the log within 15 percent; the new numbers land in `belfy_env.py` with the log named next to them.
9. **Brain on the chip:** the same weights run as plain C loops on an ESP32-S3; the speed cap and walls-stop are plain code in the firmware. Proof: the chip picks the same move as Python on every state in `obs_cases.json`, and each pick takes under 5 ms.
10. **Camera emotion label on the robot:** a ready-made face model on the camera board turns what it sees into the same emotion label the sim uses. Proof: 20 photos of me (5 happy, 5 sad, 5 neutral, 5 with no face) give the right label at least 16 times, and the brain gets it in the same 4 slots as in the sim.
11. **First free flight:** in a padded, clear room, tether nearby. Proof: 20 tries to the beacon dock, with video, the reach count and bumps per trip written down next to the sim's score.

## Left open
The exact envelope (foil or latex), fan size and board get picked in ticket 8 from the weight list, not here.
