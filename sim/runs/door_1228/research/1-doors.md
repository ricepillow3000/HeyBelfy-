# Finding and remembering doors

28 December 2026. Simulator only, she has never flown. **M** = measured, **W** = worked out.

## The answer

**Test "look first, then go" first.** She turns slowly on the spot, stops when her door spotter sees a doorway, and flies at it. No parts, no turn sensor.

- In the old body she turned about 2 degrees a second, so one look around took 1 to 3 minutes (our plan of 25 December). The new body is drawn at 8 to 41 degrees a second. That's 45 to 9 seconds, plus starting up (W).
- Looking seems worth more than remembering. A pilot that took over once her nose had pointed at a door found 1.11 rooms, and the map pilot 1.74 (M, old body).
- Remembering is worth 0.12 rooms at most in our old runs: 1.40 with a perfect note that stays, 1.28 with one that shows only while she points (M). The first also knew which rooms were new.

## Ideas, best gain for the cost first

Rooms are new rooms in a 10 minute trip. In the new body the best brains find 0.34, the map pilot 1.95 (still air). "Both runs" means both practice runs.

| # | Idea | What others measured | Fit with her | Test under an hour | Pass line | Proves it wrong |
|---|---|---|---|---|---|---|
| 1 | **Look first, then go**, at the start and in each new room | Turning smartly while flying cut one corridor from 32.2 to 30.7 s ([simulator](https://ar5iv.labs.arxiv.org/html/2302.02293)). **Against it:** spinning didn't win on a [real palm-size drone](https://ar5iv.labs.arxiv.org/html/2301.12175) | A door 2 m away is 20 degrees wide. She sweeps it in 2.5 to 0.5 s (W), so turn slowly and brake early | No practice, 400 used homes. First the simulator's true door note, then the real spotter | True note: 0.64 or more. Spotter: 0.10 over the same brain without the rule, both runs, whole 95% range above 0, no more hard hits | The true note misses 0.64, or she coasts past the door |
| 2 | **Send returned light per light catcher**, not the total | ST's chip changes how many catchers it uses before every look, and [its driver](https://www.st.com/resource/en/user_manual/um2510-a-guide-to-using-the-vl53l1x-ultra-lite-driver-stmicroelectronics.pdf) can report both numbers (real chip) | Our spotter already learned from the per catcher number. Sending the total would confuse it | Score the `back` spotter on both numbers, same trips | Per catcher keeps 0.86 or more right | The total scores within 0.01, so it doesn't matter |
| 3 | **Keep the door note** 20 s after her nose turns away, moved by her guessed turn | A drawn map beside an LSTM: 66.6% against 52.4% in [unseen mazes](https://arxiv.org/pdf/1702.08360) (simulator). **Against it:** a [new memory](https://arxiv.org/pdf/2610.37203) remembered mazes 3 times better but explored about the same (simulator, then a real robot dog) | No turn sensor, so the note drifts | True note, kept against not kept, 2 runs each | Kept wins by 0.10, both runs | Under 0.05, or the win dies with her guessed turn |
| 4 | **Swap the LSTM for one built for places** (SRU) | 76.5% against 63.5% reaching a goal ([simulator](https://arxiv.org/html/2506.05997v2)). It had a wide camera and knew its own movement | Same readings, new trainer code | 2 runs each, 12 million moves | 0.10 over the LSTM, both runs | Under 0.05 |

Idea 2 protects a win, it doesn't add rooms. Ideas 3 and 4 wait for idea 1's score.

## What her sensor can really give

| Setting | Farthest on white | On grey (54%) | On dark (17%) |
|---|---|---|---|
| Whole view, 27 degrees corner to corner | 3.6 m | 3.4 m | 1.7 m |
| 8 x 8 zone, 20 degrees | 3.08 m | 2.54 m | 1.19 m |
| 4 x 4 zone, 15 degrees | 1.7 m | 1.43 m | 0.45 m |

- From [ST's datasheet](https://www.st.com/resource/en/datasheet/vl53l1x.pdf), in the dark, Long mode, 100 ms a look. Hers is Medium mode, 33 ms.
- **Sun is the big limit.** Behind a sunny window, white drops to 1.66 m, in direct sun to 0.73 m. Office light is a tenth of the sunny window.
- So "nothing there" can mean a doorway, a dark wall or sun. Check the chip's status and room light before calling it a door.
- Zones share one sensor, so [each zone costs its own look](https://www.st.com/resource/en/user_manual/um2555-vl53l1x-ultra-lite-driver-multiple-zone-implementation-stmicroelectronics.pdf).

## Don't bring back

- **Small zones.** Too short. Our half views also fell to 0.838 right in harder light.
- **Raw light counts.** They beat plain distance at finding obstacles, [0.84 to 0.60](https://arxiv.org/html/2408.03838v1), on a different chip. An [ST worker](https://community.st.com/imaging-sensors-49/vl53l1x-strongest-nearest-reflector-25320) says hers gives one averaged target.
- **Maps with "go to the nearest unknown edge".** A real drone covered 92% of an 8 x 8 m arena in 176 s, but with [4 sensors](https://arxiv.org/html/2407.06706v1) at 0.75 m/s. Ours didn't beat plain practice, even with two extra sensors.
- **Wall following.** Ours hit walls too often.
- **Rules or RL? Open.** A real car with a full laser took 115 s with RL, 183 s with the edge rule, but [RL had 2 runs](https://arxiv.org/pdf/2612.08579).

## What I couldn't find

- Anyone scoring doorway finding with one distance beam, or on a robot this slow.
- ST's range for half views (8 x 16), or for 33 ms as a number.
- Proof that a spin helps. Idea 1 rests on our own simulator.

**How I read them:** ST's datasheet tables and zone guide directly. The rest in parts or through a page reader, none whole.
