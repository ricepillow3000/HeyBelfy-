# Redesign part 1: layout and scroll motion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the one-column page into heyclicky-style sections (zigzag, side by side) with replaying scroll reveals, a scroll-following focus row, Win98 tabs and a swimming Belfy behind the hero.

**Architecture:** Plain HTML/CSS/JS in `site/`, no build step, no library. Reveals = one IntersectionObserver in `app.js` toggling a class, CSS transitions do the motion. The focus row = CSS `animation-timeline: view()` only. Hero swim = a new Rive artboard in `rive/belfy`, played by the existing `play()` helper.

**Tech Stack:** HTML, CSS, vanilla JS, Rive webgl2 2.59.0 (vendored), node:test, pytest, Playwright for checks.

**Spec:** `docs/superpowers/specs/2026-12-10-waitlist-redesign-design.md` (parts: layout, motion rules, decisions). Parts 2 (game) and 3 (shirt) get their own plans.

## Global Constraints

- Ticket HB-44 on the vault board first. One commit for the whole ticket (John's rule beats per-task commits): check and fix together, RED and GREEN lines in the message, 8 lines or fewer, no em dashes, no model names. One PR from `john/redesign-layout-hb44`.
- Colours: only sea #6086F2, mist #9FABCF, navy #25335C, ink #141C33, pink #FF9DB8, white, and mixes (`site/tests/retro-look.test.mjs` palette check stays as is).
- No library. No `setTimeout`, `setInterval`, `requestAnimationFrame` in `app.js` (`site/tests/rive-clippings.test.mjs:70`).
- No gradients, no comments in code, no shadows on windows, toys or clippings (HB-43), no negative letter spacing (`design-rules.test.mjs`).
- Reveal numbers (heyclicky, measured): hidden `opacity:0; translate:0 22px; scale:.965`; shown opacity `.55s`, translate and scale `.7s cubic-bezier(.2,.7,.25,1)`; later pieces delay `.12s` and `.24s`; observer `rootMargin:'0px 0px -2% 0px'`; class removed when the section is fully out (ratio 0), so it replays.
- Focus row numbers: off-centre rows opacity `.3`, scale `.8`; under 40rem `.15` and `.75`; full at the centre of the screen.
- Reduced motion: no reveal, no focus dim, no hero swim; everything visible.
- Keep everything that exists working: HB-29 intro stagger, dragging floats at 80rem+, clippings rip and retape, toys, seals, sounds, Belfy moods, the join form.
- Taps answer under 100 ms (docs/fun-proof.md method). The existing scroll pop (`.window:not(.float){animation:pop ...view()}`) is replaced by the reveal; do not keep both.

## Review Focus

1. A visitor scrolls fast to the bottom and back up: every section must end fully visible, never stuck at opacity 0. Test: after scrolling to the end and back to top, every `.reveal` in the viewport has `in` and computed opacity 1.
2. A browser without `animation-timeline` (Firefox today): zigzag rows must be fully visible, not dimmed. Test: CSS puts all focus-row dimming inside `@supports (animation-timeline: view())`.
3. A visitor lands on `#join` from the hero button: the join window is visible at once, not waiting for a reveal. Test: Playwright `goto('/#join')`, join window opacity 1 within 800 ms.
4. Keyboard user tabs into a hidden (not yet revealed) section: focus must not land on an invisible control. Test: `.reveal:focus-within` forces the shown state.
5. Phone 375px: no sideways scroll at any section. Test: Playwright at 360px wide, `document.documentElement.scrollWidth <= 360`.

---

### Task 1: Sections and zigzag layout

**Files:**
- Modify: `site/index.html` (sections after `.desk`), `site/style.css` (layout rules, breakpoints)
- Test: `site/tests/layout.test.mjs` (new)

**Interfaces:**
- Produces: `<section class="zig">` holding 4 `.zig-row` elements in order readme, ways, alarm, build; each row = `.zig-text` (h2 + short paragraph moved out of the window) and the existing `.window` (ids unchanged: `#readme #ways #alarm #build`); every second row has class `flip`. `<section class="sign-join">` holding `#join` (part 3 adds shirt.app before it). `<section class="from-us">` holding `#founder` then `#notes`. Every row and section child that should reveal carries class `reveal`; later pieces add `rv-late` or `rv-late2`.

- [ ] **Step 1: Write the failing test** `layout.test.mjs`:
  - `'the four zigzag rows come in order and every second one flips'`: rows' window ids equal `['readme','ways','alarm','build']`; `flip` on rows 2 and 4 only.
  - `'each row has its words beside its window, not inside one long column'`: each `.zig-row` has one `.zig-text` with an `h2`, and one `.window`.
  - `'join sits in its own section, the two letters sit side by side'`: `#join` inside `.sign-join`; `.from-us` children ids `['founder','notes']`.
  - `'wide screens use two columns, phones stack words then window'`: CSS has `@media (min-width:64rem)` with `.zig-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr)` and `.from-us{display:grid`; `.flip .zig-text{order:2}` inside it; outside any media query `.zig-row` stacks (no `grid-template-columns`).
  - `'every section still shows up once'` stays covered by `page.test.mjs:68`.
- [ ] **Step 2: Run** `cd site && node --test tests/layout.test.mjs` . Expected: 4 fail (no `.zig`).
- [ ] **Step 3: Move markup and add CSS.** `.window` loses `max-width:44rem;margin:0 auto` inside rows (the row sets width); content max width `77.5rem` (about 1240px), gutters as `.desk`. Section h2 copy for the 4 rows comes from the window's existing h2 and first line (builder writes; must pass `design-rules.test.mjs` word rules).
- [ ] **Step 4: Run** `cd site && node --test tests/*.test.mjs` . Expected: all pass (fix any old test that pinned the one-column order only if the spec changed that fact; name each in the report).

### Task 2: Reveal on scroll

**Files:**
- Modify: `site/app.js` (one observer block), `site/style.css`
- Test: `site/tests/reveal.test.mjs` (new)

**Interfaces:**
- Consumes: `.reveal`, `.rv-late`, `.rv-late2` from Task 1.
- Produces: `html.js-reveal` set by `app.js` only when `prefers-reduced-motion: no-preference`; class `in` on `.reveal` while it is on screen.

- [ ] **Step 1: Write the failing test** `reveal.test.mjs`:
  - `'hidden pieces sit 22px low, slightly small and clear, only when js says motion is fine'`: rule `.js-reveal .reveal` has `opacity:0`, `translate:0 22px`, `scale:.965`.
  - `'they come in with heyclicky timing'`: `.js-reveal .reveal` transition includes `opacity .55s` and `translate .7s cubic-bezier(.2,.7,.25,1)` and `scale .7s cubic-bezier(.2,.7,.25,1)`; `.rv-late` delay `.12s`, `.rv-late2` delay `.24s`.
  - `'one observer adds in on entry and removes it when fully gone, so it replays'`: `app.js` contains `new IntersectionObserver`, `rootMargin: '0px 0px -2% 0px'`, `classList.toggle('in'` driven by `isIntersecting`, and the `js-reveal` class added inside the existing `prefers-reduced-motion: no-preference` branch.
  - `'a focused control is never hidden'`: `.js-reveal .reveal:focus-within` sets `opacity:1;translate:none;scale:none`.
  - `'the old scroll pop is gone'`: css has no `animation-timeline:view()` on `.window`.
- [ ] **Step 2: Run** `node --test tests/reveal.test.mjs` . Expected: 5 fail.
- [ ] **Step 3: Implement** in `app.js` inside the `matchMedia('(prefers-reduced-motion: no-preference)')` branch: add `js-reveal` to `document.documentElement`, observe every `.reveal`, toggle `in` with `entry.isIntersecting`. CSS shown state: `.js-reveal .reveal.in{opacity:1;translate:none;scale:none}`.
- [ ] **Step 4: Run** all site tests. Expected: pass.
- [ ] **Step 5: Review Focus checks (Playwright, scratch script):** scroll to end and back, every on-screen `.reveal` has `in` and opacity 1; `goto('/#join')` shows join at opacity 1 within 800 ms.

### Task 3: Focus row follows the scroll

**Files:**
- Modify: `site/style.css`
- Test: `site/tests/reveal.test.mjs` (add)

- [ ] **Step 1: Failing tests:**
  - `'the zigzag row in the middle is bright, the others dim, tied to the scroll'`: inside `@supports (animation-timeline: view())` and inside the no-preference motion block: `.zig-row{animation:focus linear both;animation-timeline:view();animation-range:cover 0% cover 100%}` and `@keyframes focus{0%,100%{opacity:.3;scale:.8}50%{opacity:1;scale:1}}`.
  - `'phones dim more'`: `@media (max-width:40rem)` keyframes or variables give `.15` and `.75`.
  - `'no dimming outside @supports'`: no `opacity:.3` for `.zig-row` outside that block (Review Focus 2).
- [ ] **Step 2: Run, expect fail. Step 3: Implement. Step 4: Run all, expect pass.**
- Note: the row's `.reveal` children keep their own opacity; the focus animation sits on the row, the reveal on its children, so they multiply and never fight.

### Task 4: Win98 tabs on alarm.app

**Files:**
- Modify: `site/index.html` (`#alarm`), `site/app.js` (tab switching), `site/style.css`, `site/sound.js` (table row)
- Test: `site/tests/tabs.test.mjs` (new)

**Interfaces:**
- Produces: tab markup reused by part 3: `<div class="tabs" role="tablist">` with `<button role="tab" aria-selected aria-controls>`; panels `role="tabpanel"` with `hidden` on the inactive one. Click and arrow keys switch. A tab click plays `winbtn`.

- [ ] **Step 1: Failing tests:** alarm.app has 2 tabs `how it works` and `try it`; the first is `aria-selected="true"`; `try it` panel has a `ring the alarm` button that plays the existing `ring` sound (sound.js table row `['click', '.ring-btn', 'ring']`); tabs look raised Win98 (inset bevel box-shadow like `.window-bar i`) and the selected one joins its panel (no bottom edge); `app.js` handles `ArrowLeft`/`ArrowRight` on `[role=tab]`.
- [ ] **Step 2: Run, expect fail. Step 3: Implement. Step 4: Run all, expect pass.**

### Task 5: Belfy swims behind the hero

**Files:**
- Modify: `rive/belfy/scene.rml` (new artboard `Swim`, state machine `Swim`), `site/rive/belfy.riv` (rebuilt: `rive . --verify` then `rive . --publish=local` in `rive/belfy`, copy `build/belfy.riv`; never login, web publish, push or illustrate), `site/index.html` (a `.hero-swim` holder behind `.hero-copy`), `site/app.js`, `site/style.css`
- Test: `brand/tests/test_belfy_rive.py` (add), `site/tests/rive-belfy.test.mjs` (add)

**Interfaces:**
- Consumes: existing `play(anchor, canvas, options, ready)` in `app.js`.
- Produces: artboard `Swim` (about 120x80) with a looping `Swim` animation (body bob, fin flap) that later becomes the game sprite's source art.

- [ ] **Step 1: Failing tests:** rml has an artboard named `Swim` with a `loopValue="loop"` animation, colours only from the palette; `test_riv_matches_rml.py` covers it automatically; site: `.hero-swim` is `aria-hidden`, `pointer-events:none`, `z-index` below `.hero-copy`, and its canvas never overlaps `.actions` (Playwright: bounding boxes do not intersect at 1440 and 375); `app.js` plays it with `artboard: 'Swim'` only in the no-preference branch; an IntersectionObserver pauses it when the hero is off screen (`pause()`/`play()`).
- [ ] **Step 2: Run, expect fail. Step 3: Build the artboard and wire it. Step 4: Run** `python -m pytest -q brand/tests` and all site tests. Expected: pass.

### Task 6: Prove it like a visitor, then commit

- [ ] **Step 1: Full gate:** `cd site && node --test tests/*.test.mjs` and `python -m pytest -q docs/tests brand/tests .github/scripts`. Expected: 0 fail.
- [ ] **Step 2: Playwright screenshots:** laptop 1440x900 and phone 375x812 at top, each section mid-reveal and settled, the focus row mid-scroll, reduced motion; 360px no sideways scroll (Review Focus 5); fun-proof tap timings still under 100 ms.
- [ ] **Step 3: Fresh reviewer and verifier (pod), proof JSON `Vault/90-System/proof/HB-44.json`, then one commit:**

```bash
git add site rive brand docs
git commit -F msg.txt
```
with a first-person subject `HB-44: I laid my page out like heyclicky, with scroll pops`, a Why line, a RED line and a GREEN line.
