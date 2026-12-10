# Tamagotchi Belfy: a pet who looks after you (design)

Date: 10 Dec 2026. Ticket: HB-24 (this doc). Owner: John.

## Why
Our mission: help people like us who feel drained some weeks and great others. A small sign of hope can make your day. Belfy should feel like a living pet you can try **now**, long before the robot exists, so we can learn whether people love her.

## What it is
A Tamagotchi-style Belfy, but turned around: **she looks after you.**
- She watches how you look while you study (later, with the webcam). If you look tired or frustrated, she floats over, nudges you and gives you a hug. If you look focused, she stays close and cheers when you finish.
- **No guilt.** If you ignore her, she never gets sick, sad or dies. She just gets more **tsundere** (pouty, "hmph"), and she warms back up fast when you say hi.
- **Self-adapting:** she remembers how you come back and gets quicker to forgive over time.

## Goals
1. Step 1 (this doc's build): Belfy's moods and tsundere meter in the Godot room, with **keyboard stand-ins** for your face (no camera yet).
2. Step 2 (later doc): a small Python helper reads the webcam on the device and sends Godot one word: focused, tired or frustrated.
3. Step 3 (later doc): the same Godot Belfy as a see-through, always-on-top desktop pet.

## Non-goals (for now)
Real face reading (Step 2), the desktop window (Step 3), sounds (roadmap 1 Feb), Blender model, any phone app, any upload or account.

## Anti-goals (fails even if it works)
- Guilt: crying, getting sick, dying, "you abandoned me," streaks you can lose.
- Medical words: no "mental state," "anxiety," "therapy." She notices you "look tired or frustrated."
- Creepy: no camera without a clear on-light, nothing leaves the device, camera always optional.
- Needy: she never interrupts focus to ask for attention.

## Constraints
- Godot 4.7.2, plain GDScript, existing `sim/godot` project. Safety (speed cap, walls) stays in `belfy.gd` code, never in a mood or brain.
- John's workflow: ticket, a check that fails first, then the fix, proof with screenshots.
- Moods must be testable without Godot: the mood rules live in a small pure-logic script with a Python twin, the same way `belfy.gd` has `belfy_env.py`, and a sync test keeps the numbers the same.

## Approaches considered
1. **Godot + small Python face helper (picked by John).** Godot runs Belfy; Python reads the webcam locally and sends one word. Reuses our Python, keeps the camera part swappable and easy to prove private. Cost: two programs.
2. Everything in Godot. One program, but face reading in Godot is weak and slow to build.
3. Web or app pet. Throws away the Godot work.

## How Step 1 works (decided)
**Two dials, 0 to 100:**
- **Pout** (her tsundere level): goes up while you're away, comes down when you say hi.
- **Your vibe** (what she thinks of you): focused, tired or frustrated. In Step 1 you set it with keys.

**Pout over time away** (my call, numbers easy to tune):
| Away | Pout | What you see |
|---|---|---|
| under 1 day | 0-20 cheerful | bouncy, fins flap, floats to you |
| 1-2 days | 20-50 a little tsundere | turns away, peeks back |
| 3-6 days | 50-80 very tsundere | pretends not to notice you, stays near her nest |
| 7+ days | 80-100 max | "hmph," then floats over anyway |
Pout never goes past 100 and nothing bad ever happens at 100.

**Saying hi:** a key (H) or clicking her. Each hi lowers pout. **Forgiveness speed** starts slow and grows a little each time you come back (self-adapting), capped so she's always a bit tsundere at first.

**Your vibe reactions** (keys 1 focused, 2 tired, 3 frustrated, 0 done studying):
- focused: she floats near your desk spot and stays calm.
- tired: she floats over and does a "nudge" (small bump toward the camera).
- frustrated: she floats over and does a "hug" (squish and wrap fins).
- done: happy wiggle.
She moves using the same `step()` physics, steering herself to a target, so the speed cap still applies.

**Time:** real clock saved to a small file on the device (`user://belfy_save.json`) so time away is real days. A debug key (T) skips one day so we can test without waiting.

**On screen:** a small mood line in the HUD ("Belfy: a little tsundere") for testing. No meters or numbers shown to normal users later.

## Calls Claude made (John, check these)
- **Driving:** in Step 1 Belfy drives herself by default. Holding W/A/S/D takes over while you hold it; let go and she goes back to her mood. The nest game ("Nest reached!") and R to move the nest stay.
- **Places:** the existing green nest is her nest. A new fixed "You" marker sits at the bottom middle of the room, nearest the camera; that's your desk spot, where she nudges and hugs you.
- **Pout math:** pout is a saved number. It rises 12 per day since your last hello (smoothly, part days count), stops at 100. A hello lowers it by her forgiveness amount and restarts the away clock. It can reach 0.
- **Forgiveness:** starts at 15 per hello. Each time you come back after a day or more away, it grows by 2, up to 40. So after a long time away, the first hello never clears all her pout: she's a bit tsundere at first.
- **Vibe and pout together:** your vibe key is not a hello. Caring always wins: even when she's very tsundere, if you look tired or frustrated she comes over (with a "hmph" first). Your vibe stays until you press another key.
- **Sync test:** like today, it compares the numbers (constants) in Godot and Python, not a full Godot run. Godot isn't in the online checks.
- **Save file:** no file or a broken file means a fresh, cheerful start (pout 0). If the clock looks like it went backwards, time away counts as 0. This code saves and loads, so a fresh reviewer checks it.

## Left to the builder
Exact easing and animation shapes, file and function names, how the debug keys are shown, tuning numbers within the table above.

## Proof for Step 1
- Python twin tests: pout rises with days away, caps at 100, falls with hellos, forgiveness grows but stays capped, nothing "bad" state exists.
- Sync test: Godot mood numbers match the Python twin.
- John runs it in Godot: screenshots of cheerful, very tsundere, a nudge and a hug.
