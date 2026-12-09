# Your first 90 days (7 Dec 2026 - 1 Mar 2027)

This is the main checklist. A box only gets an [x] when the proof file in the last column exists and shows it working. The roadmap (`roadmap.md`) has the week-by-week lessons behind each task.

**Progress: 4 / 17 done** (1 more partly done)

## Week 1-2: Foundation (7 - 20 Dec)

| Done | Task | Owner | Roadmap week | Proof |
|---|---|---|---|---|
| [ ] | Install Godot and Blender | Both | 7 Dec | A screenshot of Belfy's room open on your own laptop |
| [ ] | Set up Python and Git | Both | 7 Dec | `pytest` passes in `sim/python` on your laptop |
| [x] | Create a shared repository | John | 7 Dec | `README.md` (next: invite Founder 1 as a collaborator) |
| [ ] | Complete both founder workbooks | Both | 7 Dec | Two filled PDFs; starter ideas in `docs/workbook-draft-ideas.md` |

## Week 3-4: First digital Belfy (21 Dec - 3 Jan)

| Done | Task | Owner | Roadmap week | Proof |
|---|---|---|---|---|
| [ ] | Model Belfy's seal body | John | 21 + 28 Dec | A Blender seal flying in Godot (a placeholder seal made of simple shapes is there now) |
| [x] | Create the blank room | John | done early | `sim/godot/main.tscn` |
| [x] | Implement basic floating movement | John | done early | `sim/godot/belfy.gd` (glide, drag, speed cap, bob) |
| [ ] | Create signature sounds and fin animations | John | 25 Jan + 1 Feb, pull earlier if you can | "Bel"/"Fy" sounds + 3 mood animations (a fin wiggle is in the code already) |

## Week 5-8: Intelligence (4 - 31 Jan)

| Done | Task | Owner | Roadmap week | Proof |
|---|---|---|---|---|
| [ ] | Connect Godot RL Agents | Founder 1 | Founder 1 track | Python trains Belfy inside the Godot room |
| [~] | Train basic navigation with PPO | Founder 1 | Founder 1 track | Done in the Python twin room (97% vs 10% random); still to do inside Godot |
| [ ] | Introduce obstacles | Both | 11 + 18 Jan | Learned Belfy still reaches the nest in a furnished room |
| [x] | Record and evaluate training results | Founder 1 | done early | `sim/python/evaluate.py` (random vs trained, 100 fixed tries) |

## Week 9-12: First product demo (1 Feb - 1 Mar)

| Done | Task | Owner | Roadmap week | Proof |
|---|---|---|---|---|
| [ ] | Implement programmable alarms | John | 22 Feb | Set a time in the sim; Belfy wakes up and calls |
| [ ] | Create three-tap interaction quests | John | 22 Feb | Click her head 3 times: 8-bit win sound + fin wiggle |
| [ ] | Add hide-and-seek behavior | Both | 8 + 15 Feb | She picks a safe hiding spot before the alarm |
| [ ] | Demonstrate Belfy publicly | Both | 1 Mar | A demo video labeled "simulation" |
| [ ] | Collect beta tester feedback | Both | 1 Mar | 3+ testers' answers saved in `docs/` |

## Install today (just these six)

| Tool | For | Get it |
|---|---|---|
| Godot 4.7 (4.7.2) | Belfy's world | godotengine.org |
| Blender | Belfy's body | blender.org |
| Python 3.11+ | Her brain | python.org |
| VSCodium | Writing code | vscodium.com |
| Git | Sharing work | git-scm.com |
| Godot RL Agents | Connecting the brain to the world | `pip install godot-rl` (wait until the Intelligence weeks) |

## Free learning resources

- Godot official docs, "Getting started" and "Your first 3D game"
- Blender's free "Fundamentals" videos
- Hugging Face Deep Reinforcement Learning Course
- Godot RL Agents tutorial (on its GitHub page)
- Harvard CS50 Introduction to AI with Python
- PyTorch tutorials

## Cost

All software for the digital prototype is free ($0). Not included: electricity, computer upgrades, physical parts, app store fees, hosting, and checking asset licenses before selling anything.
