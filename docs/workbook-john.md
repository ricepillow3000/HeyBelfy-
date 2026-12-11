# My workbook answers (John)

These are my own answers. Claude's starting ideas are in `workbook-draft-ideas.md`. Done so far: every section I've started: 01, 02, 03, 04, 05, 06, 12, 13 and 18.

## 01 Vision & scope
- **01.1 Promise:** Belfy is a floating baby-seal companion who gives you small nudges that add up. A tool helps you with your work, a companion helps you mentally and emotionally.
- **01.2 Top uses:** comfort, study buddy, check-ins and alarms. Each owner sets her up their own way, so no two Belfys are the same.
- **01.3 First users:** people like us: students who feel drained some weeks and great other weeks, and whose habits go up and down.
- **01.4 Success / never:** success is a small sign of hope that makes someone's day, and small wins that add up (waking on time, finishing a study session). Never: talk in English, shame you, record secretly, or make medical claims.
- **01.5 First release:** a digital Belfy in a room who moves, makes her sounds and has a personality. Hardware comes later.

## 02 Character & personality
- **02.1 Identity:** Belfy, she/her. A cute white cartoon baby seal with big sparkly eyes and pink cheeks, two little fins, floating.
- **02.2 Traits:** curious, cheerful, gentle, and a little tsundere. She acts grumpy or "hmph, whatever" on the outside, but she clearly cares: she pretends not to watch you study, then cheers the moment you finish. Never mean, needy or guilt-tripping.
- **02.3 Moods:** happy, curious, sleepy, and pouty (her tsundere side). She gets pouty if you ignore her, then warms right back up when you come say hi. (Claude's idea, change it if you want.)
- **02.4 On her own:** she explores, rests in her nest, and comes to check on you. She stays out of the way during focus time. (Claude's idea, change it if you want.)
- **02.5 Growth:** her name, look and core traits never change. Her habits grow, like her favorite spot and how she greets you. (Claude's idea, change it if you want.)

## 03 Virtual environment (Belfy's room)
- **03.1 World:** a small dorm bedroom, about 4 x 4 m, with warm lamp light and the camera above at an angle. It starts blank, then furniture gets added.
- **03.2 Objects:** bed (where she wakes you), desk (her study buddy spot), nest (where she rests), lamp (she stays away, it's hot), window (she stays away, it's drafty), plant (she checks it out), ball (she plays with it), and you (she comes close gently).
- **03.3 Movement:** she floats, but level 1 is flat (2D) with a little drag. Slow, about 0.5 m/s, with soft bounces off the walls.
- **03.4 Me in the room:** keyboard and mouse first. Later, a click to "tap her head" for the alarm.
- **03.5 Time:** a day/night clock so the alarm can happen. When the app is closed, she's asleep in her nest.
(I said yes to all of Claude's ideas for 03.)

## 04 Interaction & vocal language (Belfy's voice)
- **04.1 Voice:** just humming, no words and no English. I record my own hums and pitch them up so she sounds tiny and cute. Inspiration: like Nezuko, she only hums, but never annoyingly: short, soft hums when something happens, never nonstop, and quiet while I focus.
- **04.2 Moods:** happy is a short, bouncy "mm-mm!" going up. Curious is "hmm?" rising at the end. Sleepy is a long, low "mmmm..." that fades. Excited is a quick "mm-mm-mm!". Pouty (her tsundere side) is a short "hmph!", then she turns away. Proud of you is a happy little hum tune going up.
- **04.3 Body language:** she flaps her fins when happy, tilts toward you when curious, droops when sleepy, backs away when startled, and turns away a little when pouty.
- **04.4 Listening:** she only notices how loud you are and your tone, never your words. Simple and private.
- **04.5 Study buddy:** while you talk she hums a soft "mm", gives an "mmhmm~" at pauses, a curious "hmm?" after a long quiet, and her happy hum tune when you finish.
(I picked humming after hearing real seal sounds. Claude's ideas for the rest, which I said yes to.)

## 05 Brain, memory & boundaries
- **05.1 Senses:** she knows where I am, the walls and things in the way, her nest, the time, her battery, and how loud the room is. She also reads my face (happy, tired, sad, focused).
- **05.2 What comes first:** 1) staying safe, 2) my alarm, 3) low battery, so she goes home, 4) I look down, so she comes to comfort me, 5) what I asked for, 6) playing and exploring.
- **05.3 Never:** she never flies near my face, never flies when a fan is on, never saves or sends what her camera sees, and never hums nonstop. If she's unsure, she goes back to her nest.
- **05.4 Memory:** she remembers my routine times, her favorite spots, how I usually feel at different times of day, and her pout level. It's all kept on her, and I can see it or delete it.
- **05.5 Privacy:** her camera is on by default, since reading my face is how she looks after me. There's no camera light, so she never feels like she's watching me. What she sees is processed on her and never saved or uploaded.
(Claude's ideas, I said yes to all. Camera on with no camera light is my call.)

## 06 Learning & model training
- **06.1 Learns vs rules:** she learns smooth flying, finding her nest, getting around furniture and reading my mood. Fixed rules handle alarms, safety and schedules.
- **06.2 What she sees and does:** today she trains in a simple Python room (sim/python). Hooking her up to my Godot room comes later. Today she sees where she is, how fast she's going, where her nest is and the walls, and she has 5 moves: push forward, push back, turn left, turn right or wait. Seeing where I am and humming are planned for the Godot room.
- **06.3 Rewards:** Today: good for getting closer to her nest and landing there gently, bad for bumping walls and wasting time. Reaching me, comforting me and humming too much are planned. Her speed cap and the room walls are locked in code, so learning can't change them. No-fly zones are planned and will be locked the same way.
- **06.4 Training data:** only the simulation for now. My face data trains her only on her, just for me, and is never shared.
- **06.5 Testing her:** the same test rooms every time. Today she's compared against random moves; a simple rule-following robot to beat is planned but not built yet. Training again overwrites her old brain, so I save a copy of `sim/models/belfy_ppo.zip` first if I want to go back.
(Claude's ideas, I said yes to all.)

## 12 Phone-free mornings
- **12.1 Pain:** about 15 minutes of scrolling after I wake up, and honestly I often just go back to sleep.
- **12.2 Promise:** out of bed, and my phone untouched for the first 15 minutes. I track it with a yes or no each morning.
- **12.3 Alarm quest:** I pick the time and days. Her hum gets louder over 3 minutes. She hides only in spots I allow, and 3 gentle head pats turn it off.
- **12.4 Backup:** if she's lost or her battery is dead, the nest plays the alarm and has a stop button. An easy mode makes her come to me instead.
- **12.5 Win:** her proud hum tune, a fin wiggle, and a streak count on the nest. Never promise she fixes phone habits for good.
(Claude's ideas for 12.2 to 12.5, which I said yes to.)

## 13 Quests, routines & app
- **13.1 Setup:** first Belfy gets to know my life: what I'm doing (studying, cooking) and how I'm feeling, from my facial expressions. The goal is that she can tell on her own when I'm down, sad or not feeling like myself, and when I'm studying or doing something good like cooking. What her camera sees stays on the device. Nothing gets uploaded (see 05.5).
- **13.2 Top quests:** wake up, drink water, take breaks. Her humming while I study works like a Pomodoro timer: she hums softly during a study block, then a different hum means break time.
- **13.3 Settings:** I can set the days, time, loudness, hiding on or off, the number of head pats, quiet hours and vacation mode. It's all saved on Belfy, so she works without Wi-Fi.
- **13.4 Signals:** each quest gets its own hum, so I learn them. It feels personal, like a little song just between us.
- **13.5 App:** there will be an app, but later. Until then, her nest has mute, stop, reset and go-home buttons. (Claude's idea, change it if you want.)

## 18 Founder alignment
- **18.1 Why us:** Honestly, we don't know yet if we're the right people. But we have a mission: to help people like us who feel drained from time to time and whose days are up and down. Some weeks feel good, some feel bad, and sometimes a small sign of hope can make your day. That's what I want to build.
- **18.2 Rank:** 1) non-English voice, learning, simplicity. 2) personality, comfort. 3) price. Last: phone-free alarm. I care a lot about the vibe and the look.
- **18.3 Skills and hours:** as many hours as I can, about 2 to 3 hours every day. I own the world and body: Godot, Blender, physics.
- **18.4 Disagreements:** data decides first. If it's still a tie, I decide.
