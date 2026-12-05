# Workbook draft ideas (for John to rewrite)

These are **starting ideas written by Claude, not John's answers.** The workbook says to fill your own copy before comparing with your co-founder, so treat every line as a prompt to agree with, change or cross out. Put TBD where you aren't sure.

Fill these first: 01-04, 12-13, 18.

## 01 Vision & scope
- **01.1 Promise (one sentence):** Belfy is a little seal creature for students and young workers who want to start the day without their phone, and she makes getting up feel like playing with a pet.
- **01.2 Top three uses:** 1) phone-free alarm, 2) study/work buddy, 3) rubber duck for coders. (Pet and routines come with these.)
- **01.3 First users:** college students 18-25 in dorms or small apartments who scroll in bed. Not for: babies and small kids without an adult, people who need a medical or safety alarm, homes with ceiling fans running (floating version).
- **01.4 Success / never:** users feel "I got up and didn't touch my phone." Belfy never talks in English, never shames, never records secretly, never becomes a social feed.
- **01.5 First release boundary:** digital demo = one room, Belfy moves, makes Bel/Fy sounds, does the alarm quest on screen. Can wait: hardware, helium, app store. Stop or pivot if testers don't get out of bed for a stand-in alarm.

## 02 Character & personality
- **02.1 Identity:** Belfy, she/her, baby harp-seal look (white-grey, big dark eyes, pink cheeks), oval body, two small front fins. About a 90 cm floating body if physical (see the reality check).
- **02.2 Traits:** curious (drifts over to new things), cheerful (bouncy sounds), a little stubborn (keeps calling until you come), gentle (never loud at night outside alarms). Not allowed: mean, needy, guilt-tripping.
- **02.3 States:** energy, curiosity, attention, comfort. Energy drops while flying, refills at the nest; curiosity rises when something new appears.
- **02.4 Autonomy:** she can explore, rest and say hi. She waits during focus time, goes home when tired, and stays quiet during quiet hours.
- **02.5 Growth:** name, look and core traits never change. Habits (favorite spot, how she greets you) can grow. Reset button in the app.

## 03 Virtual environment
- **03.1 World:** small dorm bedroom, about 4 x 4 m, warm lamp light, camera above at an angle. Start blank (built), then add furniture.
- **03.2 Objects:** bed (wake target), desk (study buddy spot), nest/dock (rest), lamp (avoid heat), window (avoid drafts), plant (inspect), ball (play), person (approach gently).
- **03.3 Movement:** floats in 3D, but Level 1 is flat (2D) with drag. Max about 0.5 m/s, bounces off walls softly.
- **03.4 Human presence:** keyboard and mouse first. A "tap her head" click for the alarm quest.
- **03.5 Time:** a day/night clock so the alarm can happen. When the app closes, she's "asleep in the nest."

## 04 Interaction & vocal language
- **04.1 Vocabulary:** "Bel", "Fy", "Belfy!" Light, squeaky, round voice. Record your own voices in Audacity and pitch them up.
- **04.2 Emotion to sound:** happy = high, fast "Bel-fy!"; curious = rising "Bel?"; sleepy = slow, low "fyyy..."; excited = "belbelbel-FY!"; confused = "Fy... bel?" (falling then rising); startled = one sharp "Bel!"
- **04.3 Body language:** happy fin flaps, tilt toward you when curious, droop when sleepy, back away when startled.
- **04.4 Listening:** tone and loudness only at first, no speech understanding (simpler and more private). Maybe a wake word later.
- **04.5 Rubber-duck session:** you say "Belfy, listen." She floats over and nods at pauses, gives a curious "Bel?" after a long silence, and a happy "Belfy!" when you say "got it." She stays quiet while you talk.

## 05 Brain, memory & boundaries
- **05.1 Senses (sim):** distance to walls, where the person is, the goal/nest direction, time, battery, sounds yes/no.
- **05.2 Decision rules:** safety first, then the alarm, then low battery, then the user's request, then curiosity/play.
- **05.3 Never:** fly near faces, fly with the fan on, record without the light on. Cooldowns between "attention" sounds. Safe idle = go home.
- **05.4 Memory:** favorite spots and routine times, kept on-device, viewable and deletable in the app.
- **05.5 Privacy:** mic and camera optional, processed locally, nothing uploaded by default.

## 06 Learning & model training
- **06.1 Learn, not rules:** smooth flying, finding the nest, steering around furniture. Rules: alarm, safety, schedules.
- **06.2 Observations/actions:** see the Level 1 env in `sim/` (built).
- **06.3 Rewards:** + reaching the goal gently, + getting closer, − wall hits, − wasting time. Blocked outside learning: speed cap, no-fly zones.
- **06.4 Data:** simulation only for now. No real user recordings until there's a consent plan.
- **06.5 Evaluation:** fixed test seeds, compare to random and to a simple rule-based pilot, keep old models to roll back.

## 07 Software & prototype plan
- **07.1 Platform:** desktop first (Windows/Mac), CPU only, offline.
- **07.2 Engine:** Godot 4 + Blender. Learn Blender basics with a simple oval seal first.
- **07.3 Brain interface:** Python gym now; connect to Godot later with Godot RL Agents. No LLM needed for Belfy herself.
- **07.4 Tools:** Gymnasium + Stable-Baselines3 PPO now. MuJoCo/Isaac only if physics accuracy becomes the problem.
- **07.5 Workflow:** one GitHub repo, tests on every change, a ticket list, one owner per folder (`sim/`, `site/`, `docs/`).

## 08 Physical product exploration
- **08.1 Form:** "floating" means really floating, but test a shelf or wheeled Belfy as the backup.
- **08.2 Materials:** foil gas bag + light fabric cover. Not latex or silicone (too heavy, leaks).
- **08.3 First bench prototype:** a foil balloon, a kitchen scale, then a small board + speaker + touch sensor.
- **08.4 Safety:** fully guarded props, soft fall, stop button, no LiPo charging unattended.
- **08.5 Manufacturing:** too early. Validate demand and lift first.

## 09 Testing & release criteria
- **09.1 Digital tests:** reaches the nest 90%+ of the time in held-out rooms, under 1 wall bump per episode, sounds match moods in a blind test (people guess the mood right 70%+).
- **09.2 Human tests:** 5 people, 5 mornings: did they get up, did they skip the phone, would they keep it.
- **09.3 Failures:** lost signal, dead battery, stuck in a corner, repeated taps, loud noises.
- **09.4 Physical gates:** lift margin of 10%+, 20+ min flight, safe landing on power loss.
- **09.5 Release:** both founders sign off; any safety issue = no-go.

## 10 Team, budget & milestones
- **10.1 Owners:** Founder 1 = brain (Python, RL, personality). John = world and body (Godot, Blender, physics, hardware research). Shared: content, interviews, business.
- **10.2 Budget:** $0 software. Under $50 for the first physical tests (foil balloons, scale). TBD hours/week.
- **10.3 Milestone 1 (digital demo):** John, end of Jan 2027: Belfy in a room, moves, sounds, alarm quest on screen.
- **10.4 Milestone 2 (learning):** Founder 1, Mar 2027: learned Belfy beats the rule-based one in a room with furniture.
- **10.5 Milestone 3 (hardware):** both, TBD: a bench balloon that lifts the parts for 2 weeks.

## 11 Decision & action log
Start with these:
- 5 Dec 2026: build digital first; test physics cheaply in parallel (not wait until 2028).
- 5 Dec 2026: safety stays as rules, never learned.
- Action: John, reserve @heybelfy handles + domain, by 6 Dec.

## 12 Phone-free mornings
- **12.1 Pain:** fill in your real numbers. How many minutes do you scroll after waking?
- **12.2 Core promise:** out of bed and phone untouched for the first 15 minutes. Measure it with a yes/no each morning.
- **12.3 Quest:** set time and days; sounds get louder over 3 minutes; she hides only in "safe zones" you set; 3 gentle head taps to stop.
- **12.4 Backup:** if she's lost, dead or offline, the dock plays the alarm. There's a stop button on the dock. An accessibility mode makes her come to you.
- **12.5 Celebration:** 8-bit win sound + fin wiggle + a streak counter on the dock. Hook to test: "An alarm clock you have to get out of bed to pet." Never promise: "cures phone addiction."

## 13 Quests, routines & app
- **13.1 Setup:** pair, set alarm, pick tap count, test it: 4 steps max.
- **13.2 Top quests:** wake up (tap 3x), drink water (tap when you've had it), study break (she flaps after 25 min, tap to start the break).
- **13.3 Settings:** days, time, loudness, hiding on/off, tap count, quiet hours, vacation mode. Kept on Belfy so she works offline.
- **13.4 Signaling:** each quest gets one fixed "song" (a sound pattern) so users learn it.
- **13.5 Without the app:** mute, stop, reset and go-home buttons on the dock.

## 14 RL curriculum
- **14.1 Stage 0:** built: 4 x 4 m room, random goal, 5 actions, 400 steps. Baseline: random moves (and later a simple rule pilot).
- **14.2 Stages 1-3:** walls, then furniture, then moving things. Move up at 90% success on held-out rooms; repeat a stage if success drops.
- **14.3 Rewards:** see 06.3. Watch for cheats (e.g. spinning in place to farm "closer" rewards).
- **14.4 Training:** observations that real sensors could give; fixed seeds; train/test room splits; log to TensorBoard.
- **14.5 Sim-to-real:** randomize mass, drag, drafts and sensor noise; speed limits and no-fly zones stay as code.

## 15 Floating body & motion
- **15.1 Shape:** oval about 90 x 55 x 55 cm if floating. Big eyes and cheeks printed on, fins as light fabric flaps.
- **15.2 Mass budget:** see the reality check: about 93 g for parts at 90 cm, parts need about 35-60 g.
- **15.3 Motion priority:** hover, turn, forward, fin wiggle. Backflip = stretch goal.
- **15.4 Onboard vs dock:** onboard = motors, speaker, touch, distance sensors, radio. Dock = camera processing and the brain, if weight requires it.
- **15.5 Gates:** 14-day leak test, prop guard poke test, fall test, noise under about 40 dB at night.

## 16 Nest & helium
- **16.1 Docking:** nest on a shelf; she finds it with a light beacon and the distance sensors.
- **16.2 Charging:** contact pads in the nest; a professional review before selling anything with LiPo.
- **16.3 Refill:** measure leaks first. Compare a user top-up from a party tank, a new envelope, and auto top-up.
- **16.4 Pods:** don't plan revenue on them until the leak test and shipping rules are known.
- **16.5 Service:** TBD after the prototype.

## 17 Build in public & validate
- **17.1 Audience:** students who scroll in bed. Competition: phone alarms, Clocky, mission alarm apps. Disproved if people won't get up even with the stand-in.
- **17.2 Content:** the 6 hooks from your launch plan. Always label "concept" and "simulation" on screen.
- **17.3 Experiments:** waitlist page (built), 10 interviews, stand-in alarm test. Ask about their mornings before showing Belfy.
- **17.4 Targets:** 300 signups, 10% visit-to-signup, 6 of 10 interviewees with the pain. Price ranges to ask later: $49 / $99 / $199.
- **17.5 Go/no-go:** 4 Jan 2027 meeting; both review.

## 18 Founder alignment (only you can answer these)
- **18.1 Why you:** TBD
- **18.2 Rank:** TBD (phone-free alarm, floating, non-English voice, learning, personality, simplicity, price)
- **18.3 Skills and hours:** TBD
- **18.4 Disagreements:** idea: data decides, and if it's still a tie, the owner of that area decides.
- **18.5 Next 30 days:** see the plan in `reality-check.md`.
