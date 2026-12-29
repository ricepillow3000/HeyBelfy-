# The best way to teach her, 28 December 2026

Simulator only. She has never flown. I ran no practice. "Ours" means our saved scores. A tool summed up the pages for me, except Loon, where I searched the paper's text.

## Answer

**Teach her to spot doors with right answers, then practise in still air.** In the old body a door spotter won about 0.30 rooms. No change to practice alone beat plain practice by more than luck. door-note-1228 is on that already, so it isn't ranked here.

Of the practice changes, **test credit that reaches further back first**. It's one number and 10 minutes.

Leave wind out for now. Still air practice also did better in 0.03 m/s wind: 0.289 and 0.266, against 0.242 and 0.223 for wind practice.

## Settings that look wrong

| Setting | Now | For her body | View |
|---|---|---|---|
| `smooth` | 0.95 | Credit fades after 22 s, or 1 m of flight. A door 2 m away takes 44 s | **Too short** |
| Memory lesson | 64 moves, 77 s | 5 minute pieces won nothing (-0.003), but credit still died at 23 s there | Not settled |
| Start | `nose_3` | It learned turning at 2 to 6 degrees a second. She now turns 8 to 41. It scores 0.18, like always forward | **Suspect** |
| Wind | up to 0.10 m/s, top speed 0.03 to 0.057 | About 1.5 hard hits a trip cost 1.5 points, and she finds 0.2 rooms | **Wrong** |
| One move | held 1.2 s | Her nose swings up to 49 degrees. A door 2 m away is 20 wide | Coarse, but the map pilot manages |
| Amount | 12 million moves | About 23 trips for each copy. Work below used 15 to 100 million | Small |

`gamma` 0.995 looks 4 minutes ahead, which is fine. "A look around takes 1 to 3 minutes" is from the old body. This one needs 9 to 45 s, plus getting going.

## Ideas, best first

All sources here are simulator only. Every test: 2 seeds, still air, 12 million moves, 1,200 trips at 0.71 m, about 10 minutes, unless it says so. Compare with `calm`, 0.338 and 0.346. **Pass: both runs 0.44 or more. Wrong: average under 0.38.** A pass earns more seeds, then one score in fresh homes.

| # | One change | What others measured | Its own test or line |
|---|---|---|---|
| 1 | `smooth` 0.99, credit reaches 80 s | [Memory games](https://arxiv.org/html/2505.15418v2) used 1.0, 15 million moves, 3 seeds, but didn't compare it. [Robots that sense everything](https://ar5iv.labs.arxiv.org/html/2006.05990) did best near 0.9 | None |
| 2 | Blank brain | [New bodies](https://arxiv.org/html/2508.03660): the old brain won 16 of 18, after practice on many bodies. [Changed worlds](https://arxiv.org/html/2405.19153v2): old brains did worse in 2 of 3 kinds | 30 million moves, blank against `nose_3`, 30 min. Pass: both blank runs win, by 0.10 on average. Wrong: no better |
| 3 | A fair teacher, who uses the map only for doors her nose has pointed at. She copies it less and less | Ours, old body: 1.111 against 0.881. [Teacher that sees the same](https://ar5iv.labs.arxiv.org/html/1803.03835): 7 to 10 times faster, video games. [Teacher that pays for moves the pupil can't follow](https://arxiv.org/html/2412.09149v2): 46% against 5 to 8% for copying, drone | Needs code. Fly the teacher first, 1 min. Under 0.60, stop |
| 4 | More lessons she wins about half the time | [Laser robot](https://arxiv.org/html/2408.15099): better in its hardest cases, 10 seeds. [Mazes](https://ar5iv.labs.arxiv.org/html/2010.03934): 124 against 100 | Group by lesson, door width and home size. One home gets only 13 trips |
| 5 | Wind that grows from 0 to half of each body's top speed | [Drone](https://arxiv.org/html/2501.18490v2): 3 steps worked in 20 million moves, one step failed. No wind there. [Small drone](https://ar5iv.labs.arxiv.org/html/2306.03951): practice with pushes didn't help | Pass: both 0.34 or more at 0.03 m/s and 0.31 in still air. Wrong: under `calm` in wind |
| 6 | In the old wind, charge only for hits she flew into herself | [Judge that knows the coming wind](https://ar5iv.labs.arxiv.org/html/1807.02264), a cousin of this: 25% to 3 times better | Pass: both 0.29 or more in still air. Wrong: under always forward, 0.186 |
| 7 | Pay for new floor seen | [Room explorers](https://ar5iv.labs.arxiv.org/html/2001.02192): 0.54 to 0.58 with smoother pay. Ours, pay for looking at doors: -0.004 | None |

Don't copy the full map pilot. Ours lost: -0.028 gentle, -0.187 strong. She can't see why it turns. Feeling drift needs a sensor she doesn't have.

## Real balloons and weak sensors

- [Loon balloons](https://www.gwern.net/doc/reinforcement-learning/model-free/2020-bellemare.pdf): near the goal 79% of the time against 72%, over 2,884 real flight hours. One choice every 3 minutes, `gamma` 0.993. The brain got a best guess of the wind and how sure it was. It practised for 24 days.
- [A big blimp](https://ar5iv.labs.arxiv.org/html/2203.05360): memory lifted its gain from 33% to 47%, simulator. It could sense its airspeed.
- [A tiny drone with 4 distance sensors](https://ar5iv.labs.arxiv.org/html/1909.11236): found a light in about 94% of 32 real flights, after 100,000 moves. Without a smoothed light hint, about 30%.

In Loon and the tiny drone, a hint worked out before the brain did much of the job. A door note is that kind of hint.

## What I couldn't find

- Anyone teaching a slow floating robot with one distance sensor to find rooms.
- Proof from others that too much wind ruins practice.
- A test of `smooth` on a robot this slow, so idea 1 is a guess.
- An old brain moved to a body that turns much faster.
