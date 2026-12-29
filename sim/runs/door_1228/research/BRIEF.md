# Research brief, 28 December 2026

John asked for strong web research with several helpers, a plan for what's going well and what's going badly, a way to see what's really happening, engineering and simulation tasks from it, and a lesson after each finished piece.

## Where we are (simulator only, she has never flown)
- Body: two 28 inch foil balloons stacked, 2 flippers of 22 x 15 cm hanging below, 0.54 m wide, 47 g or less, top speed 3 to 5.7 cm/s, turning 0.14 to 0.71 rad/s. All worked out, only the balloons' lift is measured.
- Sense: one VL53L1X distance sensor at the nose, up to about 3 m, a narrow cone. A Pico 2 W on her, the brain runs on a laptop over Wi-Fi, about 1 choice a second.
- Brain: PPO with an LSTM of 128, 1,024 copies at once, 12 million moves in about 5 minutes on one graphics card.
- New rooms in a 10 minute trip through 0.71 m doors, still air: map pilot 1.95, best practised brain 0.34, always forward 0.19.

## Good
Fits a real door on paper. Fast practice. Pass lines written first. A second helper catches mistakes.

## Bad
1. She can't tell where doors are, or remember them.
2. Practice learns little, and wind she can't beat ruins it.
3. No real flight or recording, so drag, push and turning are guesses. Two were badly wrong tonight.
4. We found those mistakes by luck and by a checker, late. We can't see at a glance what she's doing and why.

## Rules for researchers
At least 3 ideas each. Open the pages, don't trust the search blurb. Say if you read the whole paper, a summary, or the abstract. Give their measured number and on what robot. Say real robot or simulator. Every idea gets: cost, a test that takes under an hour, a pass line, and what would prove it wrong. Free ideas first, John can't buy parts.
