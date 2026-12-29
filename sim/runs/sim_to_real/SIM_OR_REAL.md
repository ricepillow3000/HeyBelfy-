# Can Belfy tell her simulator from real life?

A judge listens to 6 second clips of what her nose sensor tells the laptop and says "simulator" or "real".

- **50% right:** it can't tell. That's what we want.
- **100% right:** the simulator gives itself away.

It also says what gave the simulator away, like "real readings repeat" or "the simulator's timing is too even". That's our to-do list.

There's no real recording yet, so there's no real score yet. Everything below is simulator against simulator.

## John's card: 10 minutes, today

You need a tape measure, a chair and a tall box. On the chair, the box's top has to be at least 10 cm above her nose. She looks right over a lower one, and then that spot is just a bare wall again. A stack of boxes is fine.

Do it when no helpers are running. A busy laptop makes her answers look late, and the judge would blame the simulator.

1. Plug Belfy in with her USB cable and wait for 3 chirps and a steady green light.
2. Open PowerShell on the laptop, paste this line and press Enter:
   `C:\Users\john4\Claude\Projects\HeyBelfy\sim\.venv\Scripts\python.exe C:\Users\john4\Claude\Projects\HeyBelfy-sim-or-real\sim\runs\sim_to_real\record_nose.py`
3. Put her at the very edge of a table, her nose straight at a bare wall, as far away as the window says.
4. Measure from her nose to the wall, type the cm and press Enter.
5. Hands off until it beeps. With no box, her number should be close to your tape number. Then do what the window says next, until it says "All done".
6. Tell me "the nose recordings are ready".

It does 5 distances, each once with a bare wall and once with a box beside the line. It only reads, so she never moves. The files land in `Belfy-recordings` in your home folder.

Then this gives the score:
`C:\Users\john4\Claude\Projects\HeyBelfy\sim\.venv\Scripts\python.exe C:\Users\john4\Claude\Projects\HeyBelfy-sim-or-real\sim\runs\sim_to_real\judge_real.py C:\Users\john4\Belfy-recordings\real_*.jsonl`

## Does the judge work?

Yes, on the simulator. It listened to pretend recordings, minute by minute, with new dice for every try.

**The same simulator twice** should come out at 50%:

| Minutes | Right | 95 in 100 tries land between | Said "it can tell" by mistake |
|---|---|---|---|
| 10 | 49.8% | 42% and 58% | 2 of 120 |
| 30 | 50.0% | 46% and 56% | 2 of 40 |
| 60 | 50.6% | 47% and 55% | 1 of 20 |

**One known change** should be found and named. This is the smallest one it finds:

| Change | 10 minutes | 30 minutes | 60 minutes |
|---|---|---|---|
| Noisier readings (she has 20 mm) | 2 mm more | 2 mm more | 1 mm more |
| Later answers | 2 ms | 1 ms | 1 ms |
| Lost readings (5 in 100 today) | 5 more in 100 | 2 more in 100 | 1 more in 100 |
| A cone, not a line, with the box beside her | 15 degrees | 10 degrees | 10 degrees |

"Finds" means at least 8 of 10 fresh tries said "it can tell" and named the right reason. I wrote that rule down and pushed it before the test. I only tried set sizes: 0.5, 1, 2, 5 and 10 mm, 1, 2, 5, 10 and 50 ms, 0.5, 1, 2 and 5 in 100, and cones of 5, 10, 15 and 27 degrees.

The four big changes are all found in 10 minutes, 20 tries out of 20: 1 cm more noise (right 97% of the time), 50 ms later (100%), a 27 degree cone (69%) and 5 more in 100 lost (75%). The cone can't score much over 75%, because only half the spots have the box.

The later answers row assumes Wi-Fi that wobbles by about 20 ms, which is a guess. If hers wobbles more, small delays get harder to find.

## How it stays fair

- **Never the same recording twice.** Each real recording gets a simulator copy of the same spot. When the judge is tested on a pair, it learned without either one.
- **It can't spot the file, the room or the clock.** It only gets 11 clues about the readings and the answer times. Distance only counts as "how far off the tape measure".
- **It gives a range**, and it says "not enough data" with fewer than 6 recordings or a range that's too wide.
- **It says "it can't tell" only** when the top of the range is 60% or lower.
- **It was checked with planted lies:** repeated readings, uneven timing, a mark only one recording has. It also had to ignore a new date, a new room name and longer files.

## What it can't see

- **Her moves.** She has no flaps yet. I tried it on 36 minutes of pretend flying and it missed flaps 10 times weaker and even 3 times stronger. So I left moves out. For flights, play her real moves again in the simulator and compare the paths.
- **Why a reading failed.** Her Pico only sends 9999 for "nothing there" and 0 for "broken". The sensor's own reason never leaves the board. That needs a firmware change.
- **A sensor that's late by itself.** She sits still, so an old reading looks just like a new one. Only slow Wi-Fi answers show.
- **A narrow cone.** The box's far corner sits 4 degrees off the line (for a box 30 cm deep), so a cone under about 8 degrees misses it. The sensor helper read in the maker's sheet that hers is about 19 degrees side to side, and the judge found that in 3 tries out of 3. A bare wall can't show a cone at all.
- **How her real sensor mixes the box and the wall.** My pretend cone reads the nearest thing. The sensor helper found that the real one averages the light it sees (PR 272). So the real box spots should read between the box and the wall, and I haven't tested how small a mix the judge can find.
- **Dark things, sunshine and people walking by.** They aren't in the 10 spots.
- **Anything outside its 11 clues.**

## What to expect the first time

My guess is close to 100%, because the simulator's Wi-Fi answers in exactly 50 ms every time and no real Wi-Fi does. So look at the "only distance" score too. That's the one to chase first.

## What other people found

- **A judge as a ruler.** Train a judge on two piles and test it on clips it never heard. If it stays at 50%, the piles look the same ([Lopez-Paz and Oquab](https://arxiv.org/abs/1610.06545)).
- **How much data.** From their formula, worked out: 10 minutes can show a score of about 59% or more, 30 minutes about 55%, 60 minutes about 54%. Clips from one spot are alike, so real life needs a bit more.
- **What fooled people.** Apple used a judge to teach a simulator to look real. People picked the real eye picture 517 times out of 1,000, so they were guessing. Before that, they got 162 of 200 ([Shrivastava and others](https://arxiv.org/abs/1612.07828)).
- **Play real moves again in the simulator** and shrink the gap between the paths ([SimOpt](https://arxiv.org/abs/1810.05687)). A small set of old recordings can be enough ([DROPO](https://arxiv.org/abs/2201.08434)).
- **Do good scores carry over?** One team ran 9 robot brains in both worlds. The match was 0.18 out of 1. The simulator let robots slide along walls. After they tuned it, 0.84 ([Kadian and others](https://arxiv.org/abs/1912.06321)).
- **Judges cheat.** One could name which photo collection a picture came from, far better than luck ([Torralba and Efros](https://people.csail.mit.edu/torralba/publications/datasets_cvpr11.pdf)). Mixing one person's data into learning and testing makes scores look too good ([Saeb and others](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5441397/)).
- **A gap in the readings isn't always a gap in the flying.** One team says to also check what the robot does with the readings ([GPS and motion sensor study](https://arxiv.org/abs/2403.11000)).
