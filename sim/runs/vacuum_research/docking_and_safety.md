# What robot vacuums can teach Belfy: docking, charging, bumping, getting unstuck, staying safe

Written 2026-12-23. Research only. No repo file was changed.

Labels:
- **Measured**: someone tested it. I say who, and how weak the test is.
- **Maker**: a manual, a patent or the maker's own code says so. A patent says what they designed, not what ships.
- **Our sim**: I ran it today on practice homes (seeds 10200 and up, never 2000 to 2199).
- **Guess**: mine.

Every Belfy number about push, drag and weight is still a guess in body.json, so "our sim" results lean on those guesses.

## The short version

1. Vacuums dock with two beams that overlap in a thin middle strip. The beam only helps in the last few meters.
2. Today's safety reflex would stop Belfy from ever landing nose first. Vacuums have the same clash and turn the dodge off when they want the dock.
3. Going home at 20% battery is too late in a big home at her real speed.
4. Slowing earlier in front of a wall did not cut her hard bumps in our sim. Most of the hits come from the side, where one front sensor can't see. A second sensor cut them by more than half.
5. Contact pins need hundreds of times more push than her flaps have, so a vacuum style charging dock will not work.

## 1. Coming home

### The beams

- The dock sends three signals. A red beam and a green beam point forward, side by side, and a short all-around "force field" sits close to the dock. **Maker**: [Create 2 manual, pages 24 to 25](https://cdn-shop.adafruit.com/datasheets/create_2_Open_Interface_Spec.pdf).
- Codes for the Roomba 600 dock are 161 force field, 164 green, 165 green and field, 168 red, 169 red and field, 172 red and green, 173 all three. A virtual wall sends 162. **Maker**, same pages. The table is badly laid out in the PDF, so I matched names to numbers by order.
- The robot has three receivers: one all-around, one left, one right. **Maker**, same manual.
- Steering is simple. Only green: go right. Only red: go left. Both: drive straight. The overlap strip should be as thin as practical. **Maker**: [US9215957](https://patents.google.com/patent/US9215957B2/en).
- Each beam can be 5 to 60 degrees wide or more. The light blinks at 38 kHz with a slower 500 Hz pattern on top. **Maker**, same patent.
- When she isn't looking for the dock, the field makes the robot turn away: spin until the signal is gone, then 20 degrees more, or a random 0 to 135 degrees. **Maker**, same patent. So the same dock says "come" or "stay away" depending on what the robot wants.
- Near the dock it slows down, then stops on a bumper press or when the contacts touch. **Maker**, same patent.
- Another maker's design, the Kobuki, splits the space into left, center and right, each near or far. **Maker**: [Kobuki docs](https://kobuki.readthedocs.io/en/devel/docking.html).

### When it can't see the dock

- Medium battery: carry on as normal and take the dock if a beam turns up. Low battery: switch off the vacuum and look on purpose. **Maker**: US9215957.
- Seeing only the close field is still a clue. The robot can circle the dock until it meets a beam. **Maker**, same patent.
- "Seek dock" on a Roomba means drive onto the dock the next time it meets the beams. It is not a planned route. **Maker**: Create 2 manual.
- On the Create 3 the dock action [fails if the robot is too far away](https://iroboteducation.github.io/create3_docs/api/docking/). In iRobot's own simulator it [gives up after 30 seconds](https://raw.githubusercontent.com/iRobotEducation/create3_sim/main/irobot_create_common/irobot_create_nodes/src/motion_control/docking_behavior.cpp) and is refused if the dock isn't visible. **Maker**.

### How often docking works

I found no number from a vacuum maker. What exists:

| Who | Result | How much to trust it |
|---|---|---|
| [A blog test](https://cablelead.com/testing-the-limits-how-far-can-smart-home-devices-be-from-th) | Beam-only robot: 9 to 10 of 10 from 1 to 3 m in clear view. Past 4 m or behind furniture: 30 to 50% | Measured, weak. One flat, unnamed robot, 10 tries each |
| [A factory cart paper, 2024](https://www.mdpi.com/2076-3417/14/19/8606) | Beam only 50%, laser only 70%, laser, camera and beam together 95% | Measured, weak. It never says how many tries |
| [A home patrol robot paper](https://www.researchgate.net/publication/252061434_Automatic_Docking_System_for_Recharging_Home_Surveillance_Robots) | 90% of 60 tries | Measured. I only saw a search summary, not the paper |

The three agree on one thing: a beam is good up close and poor far away or behind furniture.

### Virtual walls and lighthouses

- A virtual wall blocks an opening in three settings: up to 3 ft, 4 to 7 ft, and 7 ft or more. **Maker**: [Roomba manual, page 8](https://www.manualslib.com/manual/622827/Irobot-Roomba.html?page=8).
- A lighthouse is a gate. It keeps the robot in one room for about 25 minutes, then lets it into the next, then helps it back to the dock. **Maker**, same page.
- For Belfy a small beacon in a doorway could mark "nest is this way". Guess. A map may do the same job for free, and another researcher has that part.

### Balloon robots that dock

- A Japanese team taught an indoor blimp to land on a charger ([Kawamura and others](https://link.springer.com/article/10.1007/s10015-007-0451-y)). I could only read the abstract. No success rate there.
- A Lisbon team docked a blimp with a camera. The hard part was sideways error, because a blimp can't move sideways. It has to turn, and turning pushes it off its line. **Measured**, one run plotted, called preliminary: [paper](https://vislab.isr.tecnico.ulisboa.pt/publications/01-ecc-dock.pdf). Belfy has the same problem.

### What our own files say about her nest

- homes.py puts the nest 0.30 m from its wall. Her radius is 0.349 m and she lands within 0.25 m of the spot. So when she lands facing the wall, her front sensor reads 0.20 m at most. Her reflex backs her off at 0.45 m. **She can't land nose first while the reflex is on.** This is arithmetic, not a flight.
- drafts.py already gets round this by backing her home. She has no sensor behind her, so she backs in blind.
- How much floor has a clear line to the nest (**our sim**, 40 homes each):

| Home | Within 3 m | Any distance up to 8 m | In front of the nest only (120 degrees), 3 m | Same, 8 m |
|---|---|---|---|---|
| Bedroom (level 0) | 67% | 100% | 50% | 81% |
| Big home (level 9) | 16% | 23% | 8% | 12% |

So a beam can finish a landing. It can't bring her home across a big home.

## 2. Battery

- iRobot's patent has three levels: high (work and avoid the dock), medium (take the dock if you see it), low (drop everything and look). It gives no percentages. **Maker**: US9215957.
- It can count the charge going in and out, watch the voltage, or run a timer. **Maker**, same patent. The Roomba reports charge and capacity in mAh every 15 ms. **Maker**: Create 2 manual.
- It can leave the dock early if only a small job is left. **Maker**: US9215957.
- Roborock goes home under 20% and starts again around 80%. **Maker**, second hand: a shop listing and a staff reply on [their forum](https://forum.roborock.com/discussion/3036/partial-recharging-after-low-battery). I couldn't open the forum page and only saw the search summary.
- iRobot publishes no percentage that I could find.

### What Belfy has

- Her firmware rests the flaps under 3.45 V. Nothing tells her to go home first. The laptop only shows the voltage.
- That stop has no memory. When the flaps rest, the voltage can climb back, and the next command starts them again. I read this in the code. I have not seen it happen.
- home_day.py (on another branch) goes home at 20%. That sim flies at up to 0.3 m/s. Her real body tops out near 0.14 m/s.
- **Our sim**, her 36 inch body, a 0.05 m/s draft, 20 homes each, a pilot who knows the way, 544 mA and 340 mAh from power.py:

| Home | Got home in 600 s | Middle trip | Slow trip (1 in 10) | Trips that need over 20%, or never get home |
|---|---|---|---|---|
| Bedroom | 95% | 178 s, 8% battery | 390 s, 17% | 15% |
| Big home | 60% | 385 s, 17% battery | 585 s, 26% | 65% |

- She needs about 60 to 70 seconds for each meter of walk, and up to about 150 on a bad trip. So the time to leave depends on how far away she is.

## 3. Bumping and getting stuck

### Slowing down and bumping

- iRobot looks 1 to 10 inches ahead, best 1 to 4, and drops from 300 to 100 mm/s before it touches. **Maker**: [US8600553](https://patents.google.com/patent/US8600553B2/en). Belfy's firmware has the same idea: under 0.9 m her power drops to 30%.
- The bumper has six light sensors across the front and sides. **Maker**: Create 2 manual. The Create 3 has [seven](https://iroboteducation.github.io/create3_docs/api/hazards/).
- After a bump it picks a random new way, 90 to 270 degrees from the obstacle. **Maker**: [US6809490](https://patents.google.com/patent/US6809490B2/en).
- In iRobot's simulator the reflex backs up 5 to 15 cm at 0.14 m/s for at most 10 s. If the trouble keeps coming back, the whole chain stops at 45 cm or 30 s. **Maker**: [reflex code](https://raw.githubusercontent.com/iRobotEducation/create3_sim/main/irobot_create_common/irobot_create_nodes/include/irobot_create_nodes/motion_control/reflex_behavior.hpp).
- The Create 3 has no cliff sensors at the back, so it [never backs up further than it knows is safe](https://iroboteducation.github.io/create3_docs/api/safety/). **Maker**. Belfy's reflex has no such limit. It repeats for as long as something is near.

### Escape moves, from US6809490 (**Maker**)

| Trouble | Move |
|---|---|
| A little stuck | Turn 45 to 90 degrees on the spot, a random way |
| Very stuck | Turn 90 to 270 degrees |
| Tight spot, like chair legs | Follow the edge until it turns 60 degrees with no bump, or 170 degrees in all |
| Brush jammed | Brush off, turns at 1, 4 and 7 s, brush back on at 13 s |
| Wheel hangs | Kick the wheels backward for a moment. Fine if it clears in 2 s |
| Bumper held in for 10 s | Shut off and call for help |
| Cliff seen for 10 s | Shut off |
| Wheels hang for more than 2 s, or many times | Shut off |

The key idea is panic that grows, then giving up.

### Telling stuck from slow

- Brush: a counter goes up while the motor stalls and down when it doesn't. About 1 second of steady stall starts an escape. **Maker**: US6809490.
- A small wheel with no motor. If the driven wheels turn and it doesn't, she is stuck. The manual calls it stasis: 1 means moving forward. **Maker**: Create 2 manual, packet 58.
- Wheels, gyro and motor current that disagree. Low current and a wrong path means a wheel is off the floor. **Maker**: [US8961695](https://patents.google.com/patent/US8961695).
- Driving forward, not moving, and nothing in the way means tangled. If it happens in one place again and again, mark it on the map and stay away. **Maker**: [US7805220](https://patents.google.com/patent/US7805220B2/en).

### What I tried for Belfy (our sim)

Judged setup: middle body, 0.05 m/s draft, 180 s trips, only the front sensor. 30 practice homes a row unless I say so. Two players: her brain, and "always forward", which shows what the reflex does alone.

**Braking earlier.** I made the reflex start further out when she closes in faster.

| Player, home | Hard bumps a trip today | With early braking |
|---|---|---|
| Always forward, bedroom | 0.77 | 0.70 |
| Always forward, big home | 0.43 | 0.43 |
| Her brain, both | 0.00 | 0.00 |

It did not help. A version that brakes without turning gave 0.73 and 0.30.

**Why.** I looked at all 36 hard bumps with today's reflex. 26 came from sideways drift, 9 from the nose, 1 from the tail. The front sensor saw 1.3 to 1.6 m of clear space when half of them happened.

**A second sensor**, always forward:

| Second sensor | Bedroom | Big home |
|---|---|---|
| None (today) | 0.77 | 0.43 |
| 28 degrees left (body.json's plan) | 0.27 | 0.17 |
| 45 degrees left | 0.23 | 0.03 |
| 90 degrees left | 0.33 | 0.07 |

Any second sensor helps a lot. Which angle is best is not settled, because the gaps between angles are only a few bumps. Always forward is not her brain, so the angle needs a run with a trained brain too.

**A front sensor that lies.** I made the front always say "nothing there".

| Home | Hard bumps a trip, seeing | Blind |
|---|---|---|
| Bedroom | 0.00 | 0.03 |
| Big home | 0.00 | 0.13 |

She also saw about as much floor blind (6.7 against 6.4 m2, and 4.0 against 4.1). So her brain stays safe mostly because she flies slowly, 0.015 m/s on average. That is worth knowing before we credit the sensor.

**Stuck.** Her brain moves less than 10 cm in 20 s for 6 to 10% of a trip. The longest spell in 60 trips was 68 s. She was touching something in only 10 to 22% of that time. So she is mostly hovering, not stuck. A stuck rule has little to fix in today's sim, which has no cables, curtains or strings.

## 4. Safety

- In safe mode a Roomba stops every motor when it sees a cliff while going forward, when a wheel drops, or when a charger is plugged in. **Maker**: Create 2 manual. It refreshes its sensors every 15 ms. I found no published stopping time.
- A dark floor looks like a cliff, so the robot backs off and reports error 6. **Maker**: [iRobot help](https://support.irobot.co.uk/articles/en_US/Knowledge/8960). It is annoying, but it fails the safe way: a missing echo means danger.
- Belfy fails the other way. Her firmware turns a weak or failed echo into 9999, which means open air. Black cloth, glass, a mirror or a dirty lens can look like open air. A broken reading is safe, because it counts as a wall. A quiet sensor is safe, because it stops her after 0.5 s. I read this in the code. A real black cloth test on the bench would show if it matters.
- I also tried losing the echo close to walls in 15 bedrooms. Her brain still had no hard bump, so there is nothing to fix in the sim yet.

### Rules they must meet

- [IEC 60335-2-2](https://cdn.standards.iteh.ai/samples/101243/76a3d1c6c840492595bb6068b9f674b2/IEC-60335-2-2-2019.pdf) covers vacuums, robot ones and their docks included. I could only read the free sample. I did not find its stair or bump rules.
- [UL 3300](https://www.ul.com/news/ul-3300-outline-investigation-helps-advance-safety-consumer-service-and-education-robots) covers robots that serve, talk, teach or entertain near people. It looks at movement, fire and shock, and people handling the robot. This one fits Belfy better. The full text costs money.

## 5. Real failures

- **Batteries.** I found no US recall of a home floor robot. I did find two for pool robots. [Aiper](https://www.cpsc.gov/Recalls/2023/Aiper-Elite-Pro-Cordless-Robotic-Pool-Vacuum-Cleaners-Recalled-Due-to-Burn-and-Fire-Hazards-Distributed-by-Shenzhen-Aiper-Intelligent-Co-Recall-Alert), 2023: about 22,000 sold, 17 overheated, one small burn. The cause was plugging the cord in without its adapter. [Wybotics](https://www.cpsc.gov/Recalls/2026/Wybotics-Recalls-Robotic-Pool-Vacuums-Due-to-Burn-and-Fire-Hazards), April 2026: about 5,000 sold, 10 overheated or burned, some while not charging. **Measured** (official reports).
- **Hair.** In 2015 a robot vacuum [caught the hair of a woman napping on the floor](https://www.cbsnews.com/news/south-korea-woman-hair-stuck-in-robotic-vacuum-cleaner) in South Korea. Firefighters freed her. Belfy has no brush, but flaps and hanging wires can still catch hair.
- **Pets.** iRobot added a camera and [promises a new robot if it hits pet mess](https://www.irobot.com/en_US/us-pet-promise.html). **Maker**.
- **Dirt.** A dirty bumper or cliff sensor makes a robot [circle or only go backward](https://www.ifixit.com/Wiki/iRobot_Roomba_650_Troubleshooting). The fix is wiping it. User reports.
- **Cables and dark floors** are common complaints. I found no study that counts them.

## 6. What does not carry over

- **Contact pins.** Charging pins want [60 to 120 grams of push each](https://promaxpogopin.com/pogo-pin-connector/pogo-pin-design) (**Maker**). Her flaps push about 0.1 gram (our estimate). That is 600 times too little for one pin. A strong magnet would hold her but she could never pull free. My guess at an answer: a magnet in the nest that switches off, and a thin steel dot on her.
- **Bump and turn.** A vacuum bumps all day. Belfy must not, and a 90 degree turn takes her about 9 s.
- **Stopping the motors to be safe.** A vacuum stops at once. Belfy drifts for meters. Cutting the flaps does not stop her, it only stops the pushing.
- **1 second stuck timers.** From still she moves about 16 cm in 10 s at her normal power. Any timer needs 20 s or more.
- **Wheel clues.** She has no wheels, no idle wheel and no motor current sensor.
- **Cliff sensors and wheel drop.** She floats. What matters for her is height, and the sim has none.
- **Pushing against walls to line up.** Her flaps are too weak and her skin is foil.

## 7. Parts and weight for a nest beam

| Part | Where | Weight | Source |
|---|---|---|---|
| 3 small infrared receivers (TSOP38238 kind) | On her | About 1 g for three | Guess. The [datasheet](https://components101.com/sites/default/files/component_datasheet/TSOP38238-IR-Receiver-Datasheet.pdf) gives no weight. It lists 0.35 mA and half range at 45 degrees off center |
| Wires for them | On her | 1 to 2 g | Guess, from our 1 to 1.2 g a meter |
| Infrared lights and a small board | In the nest | 0 g on her | |
| Steel dot for a nest magnet | On her | Under 0.5 g | Guess |
| Ready-made beacon board, to compare | On her | [5.9 g](https://pololu.com/product/701/specs) | Maker. Too heavy, needs 6 V, retired |

Total on her is about 2 to 3.5 g. The plan has 5 to 21 g of lift left over before clay. She needs 3 free pins on her Pico.

## 8. Ideas, best first

1. **Leave for home by distance.** Go when the battery left is under walk home times the slow-trip cost, plus some in hand. Files: home_day.py, and drafts.py for her real body. About 20 lines. No part. Test: 100 practice homes a level, share of trips that reach the nest with battery left, against a flat 20%. Drop it if the gain is under 5 points.
2. **Second sensor, and pick its angle.** Already planned, 2.4 g (measured). File: body.json, `left_present` and `sensor2_left_deg`. Test: 28, 45 and 90 degrees over 100 homes with a trained brain and with always forward. Drop the angle change if 45 does not beat 28 by 20% fewer hard bumps.
3. **Landing mode.** Near the nest, and only when she is slow, the reflex lets her come closer. File: the reflex in real_body.py first. The .ino only if John says yes. About 15 lines. Test: nose-first landings in bedrooms. Today it is 0% by arithmetic. Drop it if it lands less often than backing in (97% at 0.05 m/s in our drafts file) or hits harder (0.07 a trip).
4. **Nest beam for the last 3 meters.** Files: real_body.py for the receivers, drafts.py for the pilot. About 80 lines. New parts, about 2 to 3.5 g (guess). Test: landings with beam steering in the last 3 m and a position that is off by 0.5 m. Drop it if big-home landings rise under 10 points.
5. **Give up politely.** After about 20 s of flapping with no change in front, turn once. After 3 tries, rest and chirp. File: sim_brain.py. About 25 lines. No part. Test: count spells over 60 s. The longest I saw was 68 s, so it is likely useless until the sim has cables and curtains.

Tried and not worth it: braking earlier in front of walls.

## 9. Gaps

- No maker publishes how often its robot docks.
- No maker publishes how fast its motors stop.
- The stair and bump rules in the paid standards.
- Full text of the balloon charging paper and two docking papers.
- The real weight of the receivers. Weigh one.
- Whether black cloth, glass or mirrors fool her real sensor.
- Our sim runs are small, 15 to 30 homes a row. Treat small gaps as noise.

The scripts I ran are in the folder above this file: vac_try.py, vac_why.py, vac_more.py, vac_side.py, vac_blind.py and vac_nest.py.
