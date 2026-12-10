# Tamagotchi Belfy Step 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Belfy gets a pout (tsundere) meter that rises while you're away and falls when you say hi, and reacts to keyboard stand-ins for your face (focused, tired, frustrated, done) in the Godot room.

**Architecture:** The mood rules are pure logic in `sim/godot/belfy_mood.gd` with a Python twin `sim/python/belfy_mood.py`, like `belfy.gd` and `belfy_env.py`. Python tests prove the rules; a sync test keeps the constants equal. `main.gd` owns save/load, keys and targets; `belfy.gd` gets a self-steering mode that still goes through `step()`, so the speed cap holds.

**Tech Stack:** Godot 4.7.2 GDScript, Python 3 + pytest.

**Spec:** `docs/superpowers/specs/2026-12-10-tamagotchi-belfy-design.md`

## Global Constraints
- POUT_PER_DAY = 12, POUT_MAX = 100, FORGIVE_START = 15, FORGIVE_STEP = 2, FORGIVE_MAX = 40, "came back" = 1+ day away.
- Pout bands: under 20 cheerful, 20-50 "a little tsundere", 50-80 "very tsundere", 80+ "max tsundere". No sick, sad or dead state exists.
- Caring wins: vibe tired or frustrated always sends her to you, whatever the pout.
- Save file `user://belfy_save.json`. Missing or broken file = pout 0, forgiveness 15. Clock going backwards = 0 days away.
- Safety stays in `belfy.gd`: every movement goes through `step()` (MAX_SPEED cap, walls).
- No medical words, no em dashes, friendly HUD copy.
- Ticket HB-24 in docs/tickets.md. Branch `john/tamagotchi-step1-hb24`. Each task: check first (RED commit), then fix (GREEN commit).

## Review Focus
1. Several days away then several hellos in a row: pout must never go below 0.
2. A huge gap (a year away): pout stops at 100, forgiveness doesn't jump more than one step.
3. Hellos with no time away (spamming H): forgiveness must not grow.
4. A save file with the wrong types (text where a number goes): fresh start, no crash.
5. Holding WASD during a hug: you take over, and she resumes her mood after.

---

### Task 1: Mood rules, Python twin and Godot copy

**Files:**
- Create: `sim/python/belfy_mood.py`, `sim/godot/belfy_mood.gd`
- Test: `sim/python/tests/test_mood.py`, modify `sim/python/tests/test_godot_sync.py`

**Interfaces (Python, mirrored 1:1 in GDScript as static funcs):**
- `pout_after(pout: float, days_away: float) -> float`: `min(POUT_MAX, pout + POUT_PER_DAY * max(0, days_away))`
- `say_hi(pout: float, forgive: float, days_away: float) -> tuple[float, float]`: returns `(new_pout, new_forgive)`. new_pout = `max(0, pout_after(pout, days_away) - forgive_used)`, where forgive_used is the forgive after growth; forgive grows by FORGIVE_STEP (cap FORGIVE_MAX) only when days_away >= 1.
- `mood_name(pout: float) -> str`: "cheerful", "a little tsundere", "very tsundere", "max tsundere".
- `target_for(vibe: str, pout: float) -> str`: "you" for tired/frustrated (always), "desk" for focused, "nest" for pout >= 50 with no vibe, else "you".

- [ ] **Step 1: Write failing tests** in `test_mood.py`: `test_pout_rises_12_a_day_and_stops_at_100` (0 + 1 day = 12; 0 + 365 days = 100; negative days = no change), `test_hello_lowers_pout_never_below_zero` (pout 5, hi = 0), `test_forgiveness_grows_only_when_you_came_back` (spamming 10 hellos with 0 days keeps forgive 15; 30 returns of 1 day each end at 40; one return after 365 days only goes 15 to 17), `test_after_a_long_time_one_hello_leaves_her_a_bit_tsundere` (pout 100, one hi with forgive 40 >= 60), `test_mood_names_cover_every_pout` (0, 19.9, 20, 50, 80, 100), `test_caring_always_wins` (`target_for("tired", 100) == "you"`, same for frustrated), `test_no_bad_states` (no name contains sick, sad, dead, cry). Add `test_godot_mood_uses_the_same_numbers_as_python` to `test_godot_sync.py`, same regex style, over belfy_mood.gd.
- [ ] **Step 2:** `cd sim/python && python -m pytest tests/test_mood.py tests/test_godot_sync.py` fails with ModuleNotFoundError / missing file. Commit RED.
- [ ] **Step 3:** Write `belfy_mood.py` and `belfy_mood.gd` (`class_name BelfyMood`, `const` lines in the same `const NAME := value` format the sync regex reads).
- [ ] **Step 4:** Same command passes; full `python -m pytest` in sim/python passes. Commit GREEN.

### Task 2: Save and load (fresh reviewer required)

**Files:** Create `sim/godot/belfy_save.gd`; Python twin `load_state(text: str | None, now: float) -> dict` and `days_between(then: float, now: float) -> float` in `belfy_mood.py`. Test: `test_mood.py`.

**Interfaces:** state dict keys `pout` (float), `forgive` (float), `last_hi` (unix seconds float). GDScript `BelfySave.load_state(now: float) -> Dictionary`, `BelfySave.save_state(state: Dictionary) -> void`, using `FileAccess` and `JSON` on `user://belfy_save.json`.

- [ ] **Step 1: Failing tests:** `test_missing_or_broken_save_starts_fresh` (None, "", "not json", `{"pout":"lots"}` all give pout 0, forgive 15, last_hi = now), `test_values_out_of_range_are_clamped` (pout 500 -> 100, forgive 3 -> 15), `test_clock_backwards_counts_as_zero_days` (`days_between(200, 100) == 0`).
- [ ] **Step 2:** Run, see them fail. Commit RED.
- [ ] **Step 3:** Implement both twins.
- [ ] **Step 4:** Tests pass. Commit GREEN. Dispatch the reviewer agent on the save/load code before Task 3.

### Task 3: Belfy reacts in the room (needs John's laptop to see)

**Files:** Modify `sim/godot/belfy.gd` (add `var target := Vector2.ZERO`, `var self_drive := true`, `func steer_to(t: Vector2) -> Vector2` returning (push, turn) clamped to [-1, 1]; in `_physics_process`, use keys when any movement key is held, else steer), `sim/godot/main.gd` (load state on `_ready`, keys H hi, 1/2/3/0 vibe, T skip a day, save on hi and on quit; pick target from `BelfyMood.target_for`; nudge = short bump toward you, hug = fins wrap + squish scale 1.1, done = fast wiggle), `sim/godot/main.tscn` (a "You" marker at the bottom middle, a Mood label in HUD). Test: `sim/python/tests/test_godot_sync.py`.

- [ ] **Step 1: Failing test** `test_godot_room_has_the_mood_keys_and_you_marker`: main.gd mentions KEY_H, KEY_1, KEY_2, KEY_3, KEY_0, KEY_T and `BelfyMood.target_for`; main.tscn has a node named "You" and a HUD label named "Mood"; belfy.gd movement still only changes `pos` inside `step()` (no `pos +=` outside it). Help label text lists H, 1, 2, 3, 0, T.
- [ ] **Step 2:** Run, see it fail. Commit RED.
- [ ] **Step 3:** Build it.
- [ ] **Step 4:** All checks pass. Commit GREEN. Push, PR, merge.
- [ ] **Step 5 (STOP, move to John's laptop):** John pulls, presses Play, and sends screenshots: cheerful, very tsundere after pressing T 4 times, a nudge (2), a hug (3), and holding W during a hug (you take over, she goes back to hugging when you let go).
