# Can Belfy cross a house with the parts she has?

**Not really, not yet.** In the simulator, her best pilot gets into 0.83 new rooms on a whole battery, and 44 trips in 100 find none. Nothing here has flown on the real Belfy.

Every number below comes from [part 4 of the rule](CROSS_HOUSE_RULE.md), where the full tables live. That's 600 practice homes, still air, her nose sensor only, body commit 04bb912, a new body drawn for every trip.

| Player | New rooms by 10 min | By 37 min | Hard hits by 37 min |
|---|---|---|---|
| Never moves | 0.00 ±0.00 | 0.00 ±0.00 | 0.00 ±0.00 |
| Random | 0.19 ±0.04 | 0.45 ±0.06 | 0.07 ±0.04 |
| Always forward | 0.38 ±0.05 | 0.67 ±0.06 | 1.53 ±0.29 |
| Old wall pilot | 0.29 ±0.05 | 0.74 ±0.07 | 0.36 ±0.13 |
| **New wall pilot** | 0.36 ±0.05 | **0.83 ±0.07** | 0.29 ±0.12 |

I also flew 2 real apartments, 50 starts each. The new wall pilot beat always forward in one and trailed it in the other. 2 apartments can't tell us about homes in general.

## Her planned second sensor

It's bought (2.4 g, weighed) but not wired. On her old body it made the wall pilot worse: 0.17 fewer doors a trip (0.07 to 0.27 fewer). Steering straight by it looked better on the homes I tuned on, 1.08 against 0.83. That's a hint, not a result. Its own rule is [part 5](CROSS_HOUSE_RULE.md), and it hasn't flown.

## Ideas, not on the list

I ran out of night before these flew on her new body, so **there's no "rooms a gram" number for any part yet**. Her spare lift is about 5 to 21 g (worked out, not measured), so all of these fit by weight.

| Part | Weight | Price range | Flown on this body? |
|---|---|---|---|
| Turn sensor ("optional" on her list) | 0.6 g | $15 to $20 | No |
| 8x8 distance sensor | 0.5 g, about 100 mA | $20 to $30 | No |
| Floor sensor | About 1 g | $15 to $40 | No, and not in the simulator |

## What I'd do next

- **Part: buy nothing yet.** If one gets tested first, make it the turn sensor, in the simulator. It's nearly the lightest, and today she can only guess how far she turned. That's my hunch, not a result.
- **Method: the new wall pilot, after timing one full turn and one straight flight by hand.** It's free and weighs nothing. A real [indoor airship](https://infoscience.epfl.ch/record/88102) used simulator brains that worked after they measured its own numbers. I only read that paper's summary. In my tuning homes timing scored 0.95 against 0.83, another hint.

**What would prove me wrong**

- The turn sensor flies new homes on drawn bodies, and its gain over the new wall pilot has zero in its range. Then don't buy it.
- The real Belfy's timed half turn is far from 43 seconds. Then the simulator's body is wrong, and so is this table.
- Another helper flies the race again and new wall doesn't beat always forward.

**Not proven:** anything in moving air, anything on the real robot, and whether she fits a 90 cm door while flapping. Another helper worked out she's 90 to 96 cm wide then. The simulator only counts her 70 cm balloon.


## What other small robots did

"Real" means real hardware, not a simulator.

| Idea | Who tried it | Real? | How it went | For Belfy |
|---|---|---|---|---|
| Follow walls, no map | [Six 30 g drones](https://news.liverpool.ac.uk/2019/10/23/swarm-of-tiny-insect-inspired-drones-explores-unknown-environments/) | Yes | Saw about 80% of the open rooms in 6 minutes and flew home by radio strength | Free, but they had 4 beams and knew their speed. She has neither |
| Bounce off walls | [Robots with one touch sensor and a clock](https://cse-robotics.engr.tamu.edu/dshell/papers/irc2017coverage.pdf) | No, worked out | Covers a room with almost no senses, slowly | Free. "Always forward" is this |
| Smaller safety distance | [A robot 33 by 44 cm](https://arxiv.org/pdf/cs/0601053) | Yes | 7 cm got it through lab doors, 15 cm shut them | Needs new firmware |
| One beam on the nose | [Tiny drone in an office](https://arxiv.org/html/2403.16696v1), sensor family like hers | Yes | 10 of 10 flights crashed, mostly into glass doors | What she has |
| 4 beams and a floor sensor | [Student thesis](https://theses.liacs.nl/pdf/2024-2025-ShenYYan.pdf), 92 cm door | Yes | 5 of 5 with a clear path, 2 of 5 with a trash bin in the way | It started out facing the door |
| 8x8 distance sensor | [35 g drone](https://arxiv.org/abs/2208.12624v1) | Yes | Dodged everything at 0.5 m/s in a place it hadn't seen. Nobody asked it to find doors | [0.5 g, about 100 mA, $20 to $30](https://www.pololu.com/product/3417). Sees [at least 2.6 m to a white wall in the dark, about 1.1 m in bright daylight](https://cdn.sparkfun.com/assets/6/e/3/0/6/vl53l5cx-datasheet.pdf) |
| Turn sensor alone | I found nobody who measured one robot crossing a home with only this | | | [0.6 g, 1 mA, $15 to $20](https://www.pololu.com/product/2798) |
| Measure her own body first | [Indoor airship](https://infoscience.epfl.ch/record/88102) | Yes | Brains made in a simulator worked on the real one, after they measured its own numbers | Free: time one full turn and one straight flight |
| Floor sensor (optical flow) | The two drones above | Yes | Gives them their speed | [About 1 g, 9 mA, $15 to $40](https://www.tindie.com/products/onehorse/pmw3901-optical-flow-sensor/). Needs a lit floor with patterns |
| Rooms as dots on a simple map | [56 g drone](https://research.tudelft.nl/en/publications/visual-route-following-for-tiny-autonomous-robots/) that remembers pictures of places | Yes | Followed routes up to 100 m | Needs a camera that looks all around, and its own speed |
| Small camera | [30 g drone](https://arxiv.org/html/2505.04972v1) | Yes | Dodged 64% to 76% of obstacles | Ruled out: no camera flying |
| Wi-Fi strength | [Small robots and radio](https://cse.buffalo.edu/faculty/kdantu/pubs/dantu-icra09.pdf) | Yes | Direction was off by 7 to 30 degrees, and a glass door fooled it | Free. Good for "am I near home", not for doors |
| Small network with memory | [Blimp](https://ar5iv.labs.arxiv.org/html/2203.05360) | Flown once | Gained 47% with memory and 33% without, in the simulator. It had GPS | Free |
| Learning its own body in the air | [Walking robot](https://arxiv.org/abs/2107.04034) | Yes | Adapts in under a second | Free, but it has to feel its own motion. For her that's the turn sensor |
