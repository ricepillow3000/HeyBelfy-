# How home vacuum robots think, learn and get tested, and what Belfy can use

Written 23 December 2026. Research only. Nothing in any repo changed, and no sealed home was flown.

Each claim has a mark:
- **[measured]** someone counted it, and I read the number on the page.
- **[snippet]** a search result said it. I couldn't open the page itself.
- **[maker]** the company or the inventor says so.
- **[patent]** a patent describes it. That doesn't prove it shipped.
- **[ours]** I measured it today in Belfy's simulator, on practice homes.
- **[guess]** my own guess.

## 1. The brain

- Rodney Brooks's 1986 idea is simple behaviours stacked in layers that all run at once. A higher layer can replace a lower one's output, and the lower one keeps running. [snippet, [paper](https://www.robolabo.etsit.upm.es/asignaturas/irin/papers/Brooks86RobustLayeredControl.pdf)] The paper is a scan I couldn't read.
- The Roomba's inventor explains it with two behaviours. Cruise always says "go forward". Escape says "turn away" when the bumper is pressed. An arbiter picks the highest one that has something to say, and Escape beats Cruise. [maker, [Joe Jones](https://nautil.us/dont-fear-the-robot-237802)]
- In iRobot's patent, cliff detection comes before everything, then escape, then the cleaning patterns. Driving straight is what's left when nothing else speaks. [patent, [US6809490](https://patents.google.com/patent/US6809490B2/en)]
- An escape gets bigger when the trouble is worse. Mild trouble gives a random turn of 45 to 90 degrees. Bad trouble gives 90 to 270 degrees. If trouble keeps coming back, the robot stops completely. [patent, same]
- The first Roomba had "maybe half a dozen behaviors". After the special cases were fixed it had over 50. The hard cases were two dangers at once. [maker, [IEEE Spectrum](https://spectrum.ieee.org/roomba-inventor-joe-jones-on-weed-killing-robot)]
- The computer in that patent had 256 bytes of memory and 16 KB of program space. [patent, same]
- A Roomba 600 refreshes its sensor numbers every 15 ms. In Safe mode it stops its motors by itself on a cliff or a wheel drop, whatever the outside computer says. [maker, [Open Interface manual](https://anrg.usc.edu/ee579/spring2016/Roomba/iRobot_Roomba_600_Open_Interface_Spec.pdf)]
- It has a small free wheel that tells if it is really moving. If that wheel is too dirty to read, it reports "I can't tell", not "fine". [maker, same manual] A patent adds that the robot can then judge by motor current. [patent, [US8417383](https://patents.google.com/patent/US8417383B2/en)]

## 2. Learning

- What is clearly learned in home robots is seeing things: cables, pet mess, socks. iRobot says its camera robots spot cables, pet waste and toys. [snippet of a maker page, [support](https://homesupport.irobot.com/s/article/31161)]
- iRobot shared over 2 million pictures with one labelling company. It said over 95% of its picture set came from real homes. Dyson told the same reporter it uses more and more made-up pictures. [maker, reported by [MIT Technology Review](https://www.technologyreview.com/2022/12/19/1065306/roomba-irobot-robot-vacuums-artificial-intelligence-training-data-privacy/)]
- iRobot patented learning how to get unstuck. It uses reinforcement learning on logs of robots that got stuck. A new escape is used only after it passes a check on separate data. The parts I read give no results. [patent, [US11656628](https://patents.google.com/patent/US11656628B2/en)]
- I found no proof that any shop-bought vacuum steers with reinforcement learning. That is a gap in what I found, not proof that none does.
- Why steering stays rules: rules can be read and fixed one case at a time, and they run on tiny computers. [guess]

Reinforcement learning on real robots:

| Robot | Result | Mark |
|---|---|---|
| Lawn mower covering ground ([paper](https://arxiv.org/html/2406.04920v3)) | 90% covered in 6.0 min in the simulator and 7.0 min for real. Acting every 15 ms, not every 500 ms, cut the real time to 5.4 min. Extra practice on the real robot made that brain slower, 6.3 min. It bumped about once every 6 minutes. Its laser was simulated even on the real robot | measured |
| Tiny drone with 4 distance sensors ([paper](https://arxiv.org/html/1909.11236v6)) | Learned brain reached the lamp in 94% of real flights, hand rules in 75%. Two layers of 20 cells. The noise in training was double what was recorded. Worse with more obstacles than it had practised with | measured |
| Tiny drone with 4 distance sensors ([paper](https://arxiv.org/html/2203.14749)) | A careful brain had no crashes in 15 real runs. A brain that ignored risk crashed 5 times in 15 | measured |
| Small blimp ([paper](https://arxiv.org/html/2605.01289)) | 0.089 m average error against 0.165 m for a standard controller, on 27 targets, 3 tries each. Training changed the air numbers by only 10% and weight by 5%. It was tracked by outside cameras | measured |

Rules on top of learned brains:

- A small home robot with a language model brain and a rule-based shield went from a 27.8% crash rate to 0%, with the same 61.1% success. The shield stepped in on 7.8% of steps. Only 18 trips. [measured, [paper](https://arxiv.org/html/2606.23754)]
- On a real office robot, simple emergency braking cut crashes by 64%. A learned steering helper had 50% more crashes than a planner made of rules. The best mix learned to need the emergency brake less often. [measured, [SAFER](https://arxiv.org/pdf/2209.11789)]

## 3. Testing

- iRobot ran robots 1,500 to 2,000 hours for wear, on many floors, around 2010. [snippet and a [second-hand post](https://www.hizook.com/cnet-road-trip-looks-irobots-cool-stuff-including-roomba-testing-lab/)]
- iRobot listed home tests on a tester site from 2017. Testers ran robots several times a week for several weeks. [measured by reporters, [MIT Technology Review](https://www.technologyreview.com/2023/01/10/1066500/roomba-irobot-robot-vacuum-beta-product-testers-consent-agreement-misled/)]
- Two weeks before the moulds were due, a final test showed the first Roomba didn't pick up dirt. [maker, [Joe Jones](https://www.machinepix.com/p/machinepix-weekly-20-joe-jones-inventor)]
- An update in early 2021 left some i7 and s9 robots spinning, hitting furniture and missing their docks. iRobot rolled some back, and some owners waited weeks. [measured by reporters, [SlashGear](https://www.slashgear.com/roomba-robotic-vacuum-cleaner-software-fix-promised-in-the-coming-weeks-25661223/)]
- The measuring rules are IEC/ASTM 62885-7. The free preview has a section on how many robots to test, and a test room with a door, window, mirror, clock, pictures and curtains. I guess the decoration is there because camera robots steer by it. The number of robots and runs is behind the paywall. [the standard's contents page, [preview](https://cdn.standards.iteh.ai/samples/23200/1d4ea6c97aee44388eaa8316dd924e62/IEC-ASTM-62885-7-2020.pdf)]

## 4. Living with people

- 30 homes, 48 adults, 6 months, 149 visits. 13 homes named their Roomba in the first two weeks, and only 6 new names came after. 19 homes talked to it early on and 12 at six months. [measured, [Domestic Robot Ecology](https://faculty.cc.gatech.edu/~beki/j16.pdf)]
- In the same homes, children who loved turning it on had stopped by two months. Habits barely changed between two and six months. One home quit after five months because it kept breaking. [measured, [Robots in the wild](https://faculty.cc.gatech.edu/~beki/c42.pdf) and the paper above]
- 9 homes, 6 months: 6 stopped using it. 8 of 9 called its path "stupid" and "not understandable". 6 of 9 were afraid to let it run while they were out. [measured, [EPFL study](https://valencia.unm.edu/library/handouts/robotarticle2.pdf)]
- 30 fans: 18 felt it had feelings or a character, and 16 called it he or she. Many felt sorry for it when it was stuck and "rescued" it. They came from a fan forum, so this is the friendly end. [measured, [My Roomba is Rambo](https://faculty.cc.gatech.edu/~hic/hic-papers/Roomba-Ubicomp.pdf)]
- Eyes that show where a robot arm will move next helped people guess it, better than arrows. Trust dropped sharply when the eyes were wrong and came back slowly. [measured, two studies, sizes not on the page, [Pupil Labs](https://pupil-labs.com/blog/can-robots-communicate-intention-with-a-simple-glance)]
- Another study with 68 people found robot gaze made no difference to trust. [snippet] So don't promise that eyes build trust.
- 94 people watched a small robot make mistakes on purpose. 87% said its apology helped. That is what people said, not what they did. [measured, weak, [paper](https://arxiv.org/html/2403.14293v3)]

Privacy: at least 15 pictures from test Roombas, one of a woman on a toilet, were posted online by people paid to label them. Testers had signed papers, but the papers didn't clearly say that people would look at the pictures. The leak came from the learning pipeline, not from hackers. So "we only save pictures to train her" is the risky sentence. Belfy already has a test guard that fails if her eyes save anything or touch the network (`sim/eyes/tests/conftest.py`).

## 5. What I measured in Belfy's simulator today

Practice homes 10200 up, 0.05 m/s air unless I say otherwise. Front sensor only unless I say otherwise. The scripts and their outputs are in `work/` next to this file. "Reflex" means the rule in her firmware that backs her away under 0.45 m and slows her under 0.9 m. These runs are small, so they show big effects only.

1. **Her reflex fires a lot.** In furnished homes, 25 times a 3 minute trip for the repo's brain. In 98% of those trips it fired 4 or more times on one spot within about 30 seconds. 40 homes.
2. **I found no sign that the reflex prevents hits.** With it off, the repo's brain still had 0 hits in 60 empty rooms and 0 in 60 furnished homes. The simple pilot had 2 hits with it and 1 without, in 60 empty rooms. It does add about 0.2 to 0.45 m2 of floor. The brain is safe by being slow, not because the reflex saves her.
3. **Roomba's "try a bigger escape" didn't help.** After 3 close calls in 30 s she made one long turn until the front was clear. Floor changed by +0.09 +-0.19 m2 (empty) and +0.10 +-0.11 (furnished) for the brain, and -0.31 +-0.38 and +0.11 +-0.36 for the pilot. The loops stayed. 40 homes.
4. **Always escaping to the same side didn't help the brain.** +0.01 +-0.10 and +0.05 +-0.12 m2. 60 homes.
5. **Braking early didn't help either, even when told her true speed.** Body drawn from our guess ranges. The pilot's hits stayed at 5 and 19 in 60 trips, because it already brakes earlier than that. Always forward went from 78 to 64 and from 64 to 53, and the number of trips with a hit barely moved. So most of the hits left come from where the front sensor doesn't point. [the reason is a guess]
6. **A frozen sensor is bad for a fast pilot.** When the front number got stuck part way through, the pilot went from 2 hits to 54 in 60 empty rooms. The slow brain stayed at 0. Her firmware already notices a sensor that goes silent. It can't notice one that keeps sending the same number. We have not seen ours do that.
7. **Her mood gets stuck on sulky.** Her own mood code, 180 pretend days, after day 60. Hi every day: always cheerful. Every 2 days: a little sulky. Every 3 days: mostly a little sulky. Every 4 days or longer: at the very top of the sulk every single time. The reason is a sum. She gains 12 a day and one hi takes off 40 at most, so past 3.3 days it never comes back down.
8. **Showing the brain's turn on her face would be true, showing the pilot's would not.** The way the brain picked to turn matched how she really swung over the next 2 seconds 99% of the time. For the pilot it was 55%, because it steers against its own spin to stop. Empty rooms only.

## 6. Ideas, best first

**1. Give her sulk a softer top.** `sim/python/belfy_mood.py` and its twin `sim/godot/belfy_mood.gd`. For example, let a hi take off more the longer she waited. Test: the 180 day run. Keep it if someone who says hi every 4 days meets a max sulk 20% of the time or less, and a daily greeter still always meets cheerful. Drop it if either fails, or if John wants her to stay that sulky. A few lines and two tests. This is John's choice, because the sulk is her character.

**2. Add a frozen sensor to the race's tests.** The new `judge.py`, plus a guard in the laptop code: if she pushes forward and the number doesn't move at all, treat it as a wall. The plan has bad readings 1 in 100, but no stuck ones. Drop the guard if it doesn't bring 54 hits down to 6 or fewer, or if it costs more than 0.3 m2. A number stuck on "nothing there" looks just like a big empty room, so the guard may fail. Small.

**3. Score every brain with the reflex off too, and count how often it fires.** `score.py` or `judge.py`. It shows whether a winner is safe itself or leans on the reflex. If hits on 1,200 homes differ by 6 or fewer with and without the reflex, it tells us nothing about hits, so stop reporting it. Keep the reflex on the real Belfy either way. A few lines.

**4. Let her face show where she is about to go.** Her face code, with the turn worked out from her real or guessed spin, never from the pick alone. 8 of 9 homes found a Roomba's path not understandable. Drop it if the look is right less than 95% of the time over the next 2 s, for whichever brain wins. Medium. The simulator can check that the look is true, not that people like it.

**5. Measure her push first, then practise on a narrow range.** `body.json` and `train.py`. The blimp that flew well for real practised with changes of 5 to 10%. Our push range runs 0.0019 to 0.016, more than 8 times. Test: train one brain on the wide range and one on 10% either side of a pretend true body, and fly both on that body. Drop it if the narrow one doesn't win by 0.3 m2 with no more hits. Two training runs.

### What this adds to PLAN.md
- A frozen sensor and a reflex-off score are not in its rules.
- Its first bet, remembering the walls she can't see, gets a little support from result 5: better rules for the front alone didn't remove the hits.
- Real blimp numbers for why her push should be measured before a long training run.
- I didn't repeat its race, and I ran 40 to 60 homes a test against its 1,200.

## 7. What does not carry over

- **Bump and turn.** A Roomba stops in a moment and may touch things all day. Belfy coasts. From full speed with the reflex's push, my sum gives about 1.2 m to stop, using our guessed body numbers.
- **Backing out of trouble.** A Roomba backs over floor it just crossed. Belfy drifts, and she can't see behind her.
- **A faster thinking loop.** It helped the lawn mower. Belfy takes about 11 s to reach full spin (a guess in body.json), so I don't expect it to help. I didn't test it.
- **Random paths for a long time.** That works for a cleaner with an hour and one job. In a companion it looks stupid to people.
- **Cleaning scores.** Dust and floor passes say nothing about a friend.
- **Learning from pictures of homes.** She must never save any.
- **Extra practice on the real robot.** It made the mower worse at first, and Belfy has few flying hours.

## 8. What I could not find out

- How many robots, homes or simulated homes iRobot or others use for software tests.
- The number of runs in the measuring standard.
- Anyone testing a floating companion with people at home.
- Any shipped vacuum proven to steer by reinforcement learning.
- The numbers in the 2006 work that moved a blimp's brain from simulator to real life. The page wouldn't open. Its summary says the move worked.
- How often our own sensor freezes or gives a wrong number. Only the real board can say.

## Notes on how I worked
- The page reader kept copies of six PDFs in Claude's own tool folder by itself. I read the text from those. I downloaded nothing else.
- Quick runs, up to two at a time on a busy computer.
