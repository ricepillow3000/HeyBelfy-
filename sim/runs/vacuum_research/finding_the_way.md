# How robot vacuums find their way, and what Belfy can use

Written 2026-12-23. Goal: learn how robot vacuums know where they are and cover a home, and pick what helps Belfy.

Every claim has a label.
- MEASURED: someone tested it. I say who.
- MAKER: the maker or a patent says so, with no test shown.
- GUESS: mine.

## The short version

1. Old Roombas had no map. They drove straight until they bumped, turned a random amount, and went again.
2. That works. It covers the floor well but takes about 3 times as long or more.
3. Belfy's trained brain, with her front sensor only, does worse than this old trick in our simulator.
4. Later robots know where they are by looking at something fixed (a ceiling, walls, a beacon) and fixing their own counting mistakes with it.
5. Belfy has nothing that tells her how far she has moved. Her map code is given her true position by the simulator. That is the biggest gap.

## 1. Early Roombas

### How they picked what to do

All from the iRobot patent, US 6809490: https://patents.google.com/patent/US6809490B2/en (MAKER, opened, about two thirds of the page read)

- They start with a spiral, and stop it at the first bump.
- After that they swap between two jobs: follow the wall, or bounce around the room.
- Bouncing: drive straight, bump, then turn to a random direction between 90 and 270 degrees from the thing they hit.
- They bounce about 6 to 13 times, then follow a wall. At each bump the chance to start wall following is 0.095.
- Wall following lasts a random distance: at least 1.15 to 3.5 m, at most 1.7 to 5.2 m. The distance grows with the cleaning width and shrinks as that chance grows.
- They keep a running average of how far they get between bumps: 3/4 of the old average plus 1/4 of the newest distance. A long average means open floor, so they spiral again.
- About 6 m (20 feet) with no bump also starts a spiral.
- If they stay stuck, they turn harder: 45 to 90 degrees first, 90 to 270 degrees later.
- They do not know how big the room is. The owner pressed small, medium or large (11, 21 or 28 square meters).

### How much floor they covered

- MEASURED by Vaussard and others, 2014, seven real robots in a 15.5 square meter two room test flat, tracked by a ceiling camera, 5 to 11 runs each: https://valencia.unm.edu/library/handouts/robotarticle2.pdf (opened)
  - The slowest robot with a map finished 3 times faster on average than the robots with no map.
  - The robots with no map were slow, but reached the hard spots. Two of the camera robots missed the gap behind the sofa in half of their runs.
  - The robots with no map cannot tell when they are done, so they keep going long after the floor is covered.
  - The exact percent over time is only in a picture in the paper. I could not read numbers off it.
  - Eight of nine families called the random path stupid or impossible to understand. That matters for a companion.
- MEASURED by Palleja and others, 2010, four robots: covered floor rises fast and then flattens, and one simple curve fits it. I only saw the summary, not the paper. Found through https://dblp.uni-trier.de/db/journals/ras/ras58.html
- MAKER: a random robot needs about 5 times as long as a planned one to be sure of 98% of an empty room (same patent). This is a claim, not a test.
- SIMULATED, not a real robot: https://arxiv.org/pdf/2210.04988 (opened). A Roomba style bouncer covered 96% but made 268 bumps in an hour long run. A learning brain made 32 to 64 bumps and covered 55 to 74%. The learner got careful and stopped exploring. Our simulator shows the same thing, see part 5.
- MEASURED by a reviewer, one home: a Roomba 980 with a camera did a 16 square meter living room about twice as fast as the older bouncing model: https://spectrum.ieee.org/review-irobot-roomba-980 (opened)
- NOT CHECKED: another paper gives 83% for a camera robot, 48% for a laser robot and 25% for a random one. The page refused to open, so I would not use it. https://www.researchgate.net/publication/412910906_A_Comparative_Study_of_Navigability_and_Cleaning_Efficiency_in_Robot_Vacuum_Cleaners

## 2. Later robots: knowing where you are

### What they use

- Wheel counting. Easy and cheap, but the mistakes add up. The Roomba manual says the wheel counters go by the direction the robot meant to drive, so a push the other way is counted wrong. It also has a small free wheel that only answers "am I really moving forward?" MAKER: https://cdn.hackaday.io/files/1835247851890816/2021-04-13_iRobot_Roomba_600_Open_Interface_Spec-3.pdf (opened, pages 30 and on)
- Camera landmarks (Roomba 980). A camera looks up and forward, remembers patterns, and a floor sensor like a computer mouse counts the movement. MAKER: https://spectrum.ieee.org/irobot-brings-visual-mapping-and-navigation-to-the-roomba-980 (opened). Press stories say iRobot found that the camera was not enough by itself (search summary only)
- Spinning laser (Neato, Roborock and others). Measures the walls all around.
- A light beacon (Mint). A cube shines two spots on the ceiling. The robot learns how the signal changes across the room. MEASURED by its makers with motion cameras: average mistake 10 cm, against 26 cm for wheel counting alone and 47 cm for the raw beacon. In a bigger 5 by 4 m room it was 20 cm over 12 runs. https://www.roboticsproceedings.org/rss06/p25.pdf (opened)

### How each one fails

- Dark: owners report the first Roomba 980 giving up in dark rooms until an update (owner story, https://www.robotreviews.com/chat/viewtopic.php?f=1&t=19195, not opened). One reviewer's 980 did fine in a pitch black room (MEASURED, one home, the IEEE review above). So the answer is mixed. Lasers and Belfy's distance sensor bring their own light.
- Under tables and beds: the camera loses its landmarks (the IEEE story above).
- Carpet: wheels slip and drag. I found no good measured number.
- Black floors: both Roombas in the IEEE review stopped at black carpet because their drop sensors saw nothing coming back. GUESS: Belfy's light based distance sensor could also miss black furniture, and "nothing there" is the dangerous answer.
- Picked up: see next.

### Noticing they are lost, and finding themselves again

- Neato patent, US 11157016: https://patents.google.com/patent/US11157016B2/en (MAKER, opened)
  - It compares what it sees now with each saved map. A match needs about 80 to 90% of the points to agree.
  - It then moves about 3.7 m (12 feet) and checks again.
  - A tilt over 3 to 10 degrees, or a jolt over 0.5 to 2 g, hints that somebody carried it.
  - If it sees only one wall, it does not guess. It moves first.
- iRobot patent for the Mint, US 9534899: https://patents.google.com/patent/US9534899B2/en (MAKER, opened, most of it read)
  - It keeps the old map. It lists every place that would give this reading, moves on, and drops the places that stop fitting.
  - If two places still fit, it waits and moves more. It does not guess.

## 3. Maps

- Rooms from a map. MEASURED on 20 maps by Bormann and others, 2016: https://mirror.umd.edu/roswiki/attachments/ipa_room_segmentation/article.pdf (opened). Splitting the map at narrow spots (doorways) is the best of four ways. With furniture it still got about 87% and 95% on the two scores they use. The table is scrambled in the text I read, so treat those two numbers as likely. It often cuts hallways into too many pieces.
- Old maps. iRobot saves the map between runs, and changes a spot when the robot sees something different there, like a moved chair or a closed door. What the owner typed in wins over what the robot saw. MAKER: https://patents.google.com/patent/US20190212752A1/en (opened, first part)
- Rows. Map robots drive straight rows, then go to the leftover gaps. The Mint does one section at a time and edges last, and drives back toward its beacon to check its place. MAKER: https://www.manualslib.com/manual/876319/Mint-4200.html?page=9 (search summary only)
- After charging. The robot goes back to the part that is still uncovered. This is a patented feature that iRobot fought over in court: https://ipwatchdog.com/wp-content/uploads/2024/01/1252-Commission-Opinion.pdf (search summary only)

## 4. The cheapest good robots, closest to Belfy

- Bump and bounce robots have no idea where they are and still cover the floor.
- Tiny drones. Six 33 gram drones explored an office with 4 small laser distance sensors each, a floor watching sensor, and no map. They followed walls, then flew home by moving toward the stronger radio signal. Press releases say about 80% of the open rooms in 6 minutes, for all six together. https://www.sciencedaily.com/releases/2019/10/191023172112.htm and the radio maker's story https://www.bitcraze.io/2019/10/enabling-swarm-exploration/ (opened). I could not open the paper, so I have no count of how many got home.
- Radio steering has limits. MEASURED on Roomba based robots: direction from radio strength was off by about 7 to 30 degrees, with 100 readings at each stop. A glass door fooled it. https://cse.buffalo.edu/faculty/kdantu/pubs/dantu-icra09.pdf (opened)
- Mapping with few distance beams works if you also know your movement. MEASURED on saved robot data: with 4 beams, one building came out 0.13 m off when the method assumed square walls, and 2.8 m off when it did not. https://arxiv.org/html/2409.15736 (opened)
- Tiny drone with 4 distance cameras. MEASURED: mistakes of 33 to 46 cm without map fixing and 11 to 15 cm with it. https://arxiv.org/html/2309.12008v1 (opened)
- A 2007 thesis made a map on a very small chip with a few cheap light sensors: https://www.cs.rpi.edu/research/phdabstracts/beevers.html (opened, no numbers on that page)

## 5. Belfy today

What I read in the repo:

- `sim/runs/house1/mapper.py`: her own map, 5 cm squares, unknown, open or wall. Each square has a score that goes up when she sees a wall and down when she sees through it. She already heads for the nearest edge of what she knows. That is the same idea newer vacuums use.
- `sim/runs/house1/split.py` gives that map her true position. `PREREG.md` says so too. It also uses 36 distance beams that reach 6 m. She has one beam that reaches about 3 m.
- `sim/runs/real_body/real_body.py`: her real body. Her brain remembers 4 looks, about 1.2 seconds. She cannot know which rooms she has been in.
- Front sensor only, saved result (`one_eye/valid_one_eye.txt`): her brain saw 3.83 square meters a trip in furnished homes. Random moves saw 3.86. Always pushing forward saw 5.45, with 0.41 hard hits a trip.

### Small test 1: the old Roomba trick on her real body (MEASURED by me, in the simulator)

Front sensor only, 36 inch balloon, 0.05 m/s draft, 3 minute trips. I tried 9 settings on practice houses 10300 to 10339, picked one, then flew it once on 100 fresh practice houses, 10500 to 10599. The body numbers in `body.json` are mostly guesses, so real life may differ.

The pilot: push forward 7 moves out of 10, and rest for the others. When the front reads under 1.5 m, brake for 4.5 s, then turn one way for 4.5 to 10.5 s, then go again.

| Pilot | Empty room, floor seen | Hard hits | Furnished home, floor seen | Hard hits |
|---|---|---|---|---|
| Random moves | 6.06 | 0 | 4.33 | 0 |
| Her trained brain | 6.38 | 0 | 4.40 | 0 |
| Always forward | 9.55 | 0.70 a trip | 5.73 | 0.36 a trip |
| Roomba style | 8.79 | 0.04 a trip | 5.43 | 0.02 a trip |

Floor is in square meters a trip. The spread of each average is 0.14 to 0.22.

- Roomba style saw 38% more floor than her brain in empty rooms and 23% more in furnished homes.
- It is not safe enough yet. It made 4 hard hits in 100 empty room trips and 2 in 100 furnished ones. Our bar is zero.
- It also flaps more: 86 to 92% of moves, against 38 to 43% for her brain. That costs battery.
- GUESS at why: her brain was trained with a side sensor and learned to rest a lot. Straight flights carry her further. I did not test the reason.

### Small test 2: how much position mistake can her map stand? (MEASURED by me, in the simulator)

Her map code unchanged, with 36 beams and people off, practice houses 10400 to 10415, furnished. I fed it a position that slowly went wrong.

| Mistake per meter flown | Reached the nest | Off by at the end |
|---|---|---|
| 0% | 16 of 16 | 0 m |
| 10% | 15 of 16 | 1.4 m |
| 30% | 12 of 16 | 4.1 m |

- Her map is tougher than I expected. She steers by what she sees nearby, so an old mistake hurts less.
- This test is kind to her. She still knew her direction perfectly, had 36 beams, and her brain still got the true spot of a nest she had seen. 16 homes is a small test.

### Her stopping distance (worked out from the numbers in body.json, which are guesses)

At her normal power she tops out near 0.105 m/s. From there, full reverse needs about 1.2 m to stop. Gliding down to a gentle 0.06 m/s takes about 1.9 m. Her safety reflex starts at 0.45 m. So a vacuum's "drive until you touch, then turn" cannot be copied. She has to start turning at about 1.5 m.

## 6. Ideas for Belfy, best first

1. Roomba style pilot as her teacher and as the score to beat. Works with the front sensor only.
   - Files: `sim/runs/real_body/score.py` (add it next to "random" and "always_forward") and `train.py`. Small.
   - Useless if: on 200 fresh practice homes it cannot get zero hard hits while seeing at least 15% more floor than today's brain. If her retrained brain does not beat it, fly the simple pilot.
2. Honest position for her map. Needs a way to sense movement. Not front sensor only.
   - Files: `sim/runs/house1/split.py` and `mapper.py`. Medium.
   - Test: feed her an estimate, with wrong direction too, and cut the beams to what she has. If she still reaches the nest in 90% of 100 practice homes with 30% mistake, position fixing is not worth building. If she drops under half with 10%, a floor watching sensor goes on the parts list first.
3. Fly home by radio strength. Works with the front sensor only.
   - Her board already sends its Wi-Fi strength, so there is no new part. The transmitter must sit by the charger.
   - Files: `sim/runs/real_body/real_body.py` (a pretend radio with 5 dB of noise, and walls that weaken it). Small to medium.
   - Useless if: she gets within 1 m of the charger less than 1.5 times as often as the Roomba style pilot does by luck, in 10 minutes.
4. Follow a wall to find doors. Needs the side sensor.
   - Files: `sim/runs/real_body/real_body.py` and `score.py`. Medium.
   - Useless if: swapping wall following into the bounce pilot does not raise rooms entered per trip by 20%, or adds any hard hit.
5. Keep the map between flights, and check it before trusting it. Needs more than the front sensor.
   - Files: `sim/runs/house1/mapper.py`. Medium to large. It saves and loads, so it needs a fresh reviewer.
   - Useless if: with 2 in 10 furniture pieces moved, the second visit takes more than 80% of the steps of starting with a blank map.

## 7. What does not carry over

- Wheel counting. She has no wheels and drifts with the air even when she does nothing.
- Bump, then turn. A vacuum uses the bump as a sensor. Her touch must be rare and gentle, and she needs over a meter to stop.
- Neat rows. A 0.05 m/s draft is half her top speed, so she cannot hold a line. She also only needs to look at a place, not pass over every bit of it.
- Tight spirals. She turns slowly and slides sideways.
- Spinning on the spot to look around works, but slowly. It takes her about 11 s to reach full turning speed.
- Hugging walls and furniture edges for dirt.
- Finishing the whole home fast, or going over a spot three times. She must stay out of people's way, so "where did I last bother someone" matters more than "what did I miss".
- Escape moves that push harder when stuck. She should let go and drift.
- Spinning lasers. They are too heavy and use too much power for about 70 g of lift (GUESS, not weighed).

## 8. What I could not find

- Real covered percent, minute by minute, for an early Roomba. The best paper has it only as a picture.
- The independent lab standard for this (IEC 62885-7). Nothing free came up.
- A good test of cheap robots that only have a turn sensor and a floor sensor.
- How many of the six drones got home. The paper would not open.
- Any test of a floating balloon robot that finds its way with one or two distance sensors.
- Real numbers for how far wrong Belfy's own position would go. She has not flown.

## The small tests

- `bounce_test.py`, `tune.txt`, `confirm.txt`: test 1.
- `drift_test.py`, `drift.txt`: test 2.
- All in this folder. Practice houses only. Nothing in the project was changed.
- To read some papers I turned the copies my page reader kept into text, in `pages`.
