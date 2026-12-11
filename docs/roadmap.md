# HeyBelfy roadmap: learn while you build

How this works: every week has one thing to **Learn**, one thing to **Build** with it, a **Done when** you can prove, and a **Post** for build-in-public. Learn only what this week's build needs. If a week slips, move the whole line down; don't skip a week.

John owns the world and body (Godot, Blender, physics). Founder 1 owns the brain (Python, learning, personality). Both own content, interviews and decisions.

## The big timeline

| Phase | When | Goal | Gate to move on |
|---|---|---|---|
| 0 Foundations | Dec 2026 - Jan 2027 | Plan, tools, repo, first 3D Belfy | Workbooks compared, Belfy model in Godot |
| 1 Virtual Belfy | Jan - Mar 2027 | A room, movement, animations, a working virtual Belfy | You can fly her around a furnished room, fins and sounds working |
| 2 Learning Belfy | Mar - Jun 2027 | Learning to navigate, obstacles, personality | Learned Belfy beats a rule-based Belfy in held-out rooms |
| 3 Alarm Belfy | Jun - Sep 2027 | Alarm and quests in the sim, first app, user tests | 5 testers x 5 mornings with a stand-in, waitlist targets met |
| 4 Real Belfy | Late 2027 - 2028 | Helium, propulsion, docking, bench prototypes | Lift margin 10%+, 14-day leak test, safe-landing test |
| 5 Product | 2029 | Get ready to sell, if the numbers say go | Safety review, costs, demand |

Already done (5 Dec 2026): repo, reality check, waitlist page, workbook ideas, Level 1 blank room (97% vs 10% random).

## Phase 0 and 1, week by week (John's track)

| Week of | Learn | Build | Done when | Post |
|---|---|---|---|---|
| Mon 7 Dec 2026 | Godot editor tour: scenes, nodes, the Inspector (official "Getting started" docs) | Open `sim/godot`, fly Belfy with WASD, change her color and the room size | Screenshot of your changed room | "Day 1 of learning Godot to build a floating seal" |
| Mon 14 Dec 2026 | GDScript basics: variables, functions, `_physics_process` | Add a "boost" key and a speed readout on screen | Speed never goes over the cap (the sync test still passes) | Show the speed readout |
| Mon 21 Dec 2026 | Blender basics: move, scale, extrude, smooth shading (Blender's free "Fundamentals" series) | A simple seal: oval body, 2 fins, eyes, as separate parts | `.blend` file saved with fins as their own objects | Timelapse of modeling Belfy |
| Mon 28 Dec 2026 | Export glTF from Blender, import into Godot | Swap the primitive seal for your Blender seal | Your model flies in the room, fins still wiggle | "Belfy got a body" |
| Mon 4 Jan 2027 | Materials and lights: albedo, roughness, a warm lamp | Soft white seal look, pink cheeks, cozy lighting | Side-by-side before/after screenshot | Before/after |
| Mon 11 Jan 2027 | 3D physics: `CharacterBody3D`, collision shapes, `move_and_slide` | Real collisions with walls; a bump sound placeholder | She can't pass through walls at max speed | A wall-bump blooper |
| Mon 18 Jan 2027 | Importing assets: free CC0 furniture (Kenney, Poly Haven) | Furnish the room: bed, desk, shelf, lamp, nest | Room has 5+ objects with collisions | Room tour |
| Mon 25 Jan 2027 | AnimationPlayer: keyframes and blending | Fin flap, happy wiggle, sleepy droop animations | 3 animations play on keys 1-2-3 | Belfy's 3 moods |
| Mon 1 Feb 2027 | Audio: `AudioStreamPlayer3D`, pitch and volume | Record "Bel" and "Fy" in Audacity, play them by mood | Happy/curious/sleepy sound different (ask 3 friends to guess) | "Can you guess her mood?" |
| Mon 8 Feb 2027 | Signals and a simple state machine | Belfy states: idle, explore, curious, go home, sleep | She switches states on her own for 2 minutes without getting stuck | Belfy living on her own |
| Mon 15 Feb 2027 | Navigation: `NavigationRegion3D`, `NavigationAgent3D` | A rule-based "go home" around furniture (this becomes the baseline learning must beat) | She reaches the nest from 10 spots in the room | Rule-based Belfy vs the old random one |
| Mon 22 Feb 2027 | Input: mouse clicks on 3D objects (raycasts) | The alarm quest on screen: she calls, you find her, click her head 3 times, 8-bit win sound | Full quest works start to finish | First alarm demo, labeled "simulation" |
| Mon 1 Mar 2027 | Exporting a desktop build | Windows/Mac build friends can play | 3 friends play it and fill a 3-question form | **Phase 1 demo video** |

## Founder 1's track (same weeks, short)

| Weeks | Learn | Build | Done when |
|---|---|---|---|
| 7 Dec - 3 Jan | Gymnasium + Stable-Baselines3 basics; read `sim/python` | Level 2: walls and boxes in the Python room | Learned Belfy beats random in the furnished room |
| 14 Dec - 3 Jan | Her trained brain inside Godot (export the weights, run them in GDScript) | Her Python brain flies her around the Level 2 room in Godot | She reaches the nest from 5 seeded starts |
| 4 Jan - 31 Jan | Reward design, TensorBoard | Watch for reward cheats, add held-out room layouts | Same success on rooms she never trained on |
| 1 Feb - 1 Mar | Godot RL Agents (connect Godot to Python) | Train inside the real Godot room | Godot-trained Belfy reaches the nest 80%+ |

Moved earlier (11 Dec 2026): the brain in Godot (new row above) and a first draft of the Blender body (HB-61) now come before the January lessons, because the Level 2 room already matches Python (HB-59). Training inside Godot stays in February. The weekly rows above stay as the learning plan.

## Shared weekly rhythm

- **Monday:** pick the week's line above, make it a ticket in `docs/tickets.md`.
- **Mid-week:** build. Write the check first, see it fail, then make it pass.
- **Friday:** post the devlog. Note the numbers (views, waitlist signups, comments).
- **Sunday (20 min):** both founders review: what got done, what slipped, one decision for the decision log.

## Non-Godot dates that stay on the calendar

| When | What |
|---|---|
| 5-6 Dec 2026 | Reels go up; reserve @heybelfy and the domain |
| 7 Dec 2026 | Waitlist live |
| 11-12 Dec 2026 | Workbooks done and compared |
| 12-26 Dec 2026 | Helium balloon leak test; 10 morning interviews |
| 27 Dec 2026 - 3 Jan 2027 | Stand-in alarm test, 5 people x 5 mornings |
| 4 Jan 2027 | Go / change / pause meeting |
| 1 Mar 2027 | Phase 1 review: on to Phase 2 only if the gate is met |

## Phases 2-5, monthly (detail them when you get there)

| Month | Focus |
|---|---|
| Mar 2027 | Learning in Godot: navigation with obstacles, curriculum levels |
| Apr 2027 | Moving obstacles, a simulated person; personality states drive behavior |
| May 2027 | Drafts and sensor noise in the sim; learned vs rule-based report |
| Jun 2027 | Alarm and quest system in the sim; phase 2 review |
| Jul 2027 | First app (Flutter): set an alarm and a quest |
| Aug 2027 | User tests with the sim + stand-in alarm |
| Sep 2027 | Phase 3 review; decide floating vs shelf vs wheeled |
| Oct - Dec 2027 | Bench tests: lift, leaks, motors, prop guards |
| 2028 | Docking, charging, first flying prototype, safety tests |
| 2029 | Product prep, only if safety, cost and demand all say go |
