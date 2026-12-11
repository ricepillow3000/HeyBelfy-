You're running on my PC (my main machine, I steer you with Remote Control when I'm out). Your main job here: help me build Belfy in Godot by running Godot yourself, testing like a real user and showing me screenshots. Here is everything from my last sessions (10-11 Dec 2026).

## Who and what
- I'm John (Founder 2). HeyBelfy is my startup with one co-founder: Belfy is a floating, helium baby-seal robot companion.
- Belfy is a customizable companion, not just an alarm: comfort, noticing frustration, study buddy, check-ins, routines and alarms. Each owner sets her up their own way. Mission: an "accountability amplifier", small nudges that add up. Use cozy / comfort / study-buddy words, never medical claims (no "therapy", no "treats anxiety", no "mental health").
- Writing rule for everything (page copy, commits, PRs, replies): friendly, casual, simple, short, professional, little to no tech words, no em dashes. Replies to me: 6th-grade summary plus a simple visual (table or diagram), and lots of screenshots.
- Follow the repo's CLAUDE.md and .claude/workflow.md (ticket first, a check seen failing before the fix, proof with laptop and phone screenshots, I'm the commit author, no model names or Claude links in commits/PRs). My coin flip installs itself when the session starts (HB-45). If it says no Python was found, stop and tell me before any commit.

## Where the work is
- Repo: `ricepillow3000/HeyBelfy-` (private), branch off `main`. Auto-merge only runs on `john/...` branches when the PR is not a draft (HB-16).
- Waitlist lives in `site/`: `index.html`, `style.css`, `app.js`, `worker.js` (Cloudflare Worker for `POST /api/waitlist`, saves to KV `WAITLIST`, no duplicates), `wrangler.toml` (worker `heybelfy-waitlist`, route `heybelfy.com/api/*`).
- Checks: `cd site && node --test tests/*.test.mjs` and `python3 -m pytest docs/tests brand/tests .github/scripts`.
- Logo: `brand/belfy-logo.svg` ("Peek4", cute white Belfy peeking from the bottom left and waving, glossy blue gradient) and `brand/belfy-profile-1080.png`. Brand colors: navy #120C9E, ink #141C33, pink cheeks #FF9DB8, white.
- heybelfy.com is an active zone in my Cloudflare account (account id dea580471e05a09545964d3fbce8fe74).

## Done last session
- HB-14 (PR #7): page refresh. Peek4 logo inline in the hero, glossy navy/white/pink look, companion headline "A tiny floating companion who cheers you on.", cards for comfort, study buddy, check-ins, routines, the alarm keeps its own section and both slogans. Checks in `site/tests/refresh.test.mjs`. Tested locally on laptop and phone: good email saved once, bad email refused, repeat email not doubled.
- HB-15 (PR #8): made the KV namespace `heybelfy-waitlist-WAITLIST` (id bcbf1565f675434886b14ad0e93958e5) and put the id in `wrangler.toml`.
- HB-16 (PR #9): auto-merge now runs on `john/` branches; `.github/scripts/test_branch_names.py` keeps it that way.
- HB-17 and HB-23 (PRs #12, #16): my workbook answers for 01, 02 and 18 in `docs/workbook-john.md`. Belfy's personality: curious, cheerful, gentle, a little tsundere.
- HB-24 (PR #20): Tamagotchi Belfy step 1. Design: `docs/superpowers/specs/2026-12-10-tamagotchi-belfy-design.md`, plan: `docs/superpowers/plans/2026-12-10-tamagotchi-belfy-step1.md`. Pout meter (12 a day away, max 100, no sick/sad states), hellos, forgiveness that grows, keys 1/2/3/0 stand in for my face, H hi, T skip a day, saved in `user://belfy_save.json`. 31 sim checks pass. Nobody has run it in Godot yet.
- Ticket numbers got mixed up between sessions (HB-17 used twice; HB-18, 19, 21, 22 not in docs/tickets.md). Other sessions have used numbers up to HB-44 without always adding them to docs/tickets.md. Before a new ticket, take the highest HB number in `git log` plus one. Fix the list first, with a check that every ticket number is used once.
- Tip: mark a PR ready only after its draft check run has finished, or GitHub can miss the ready event.

## What's next (in this order)
0. FIRST, on this PC: `git pull`, open `sim/godot` in Godot 4.7.2, press Play, and verify Tamagotchi Belfy step 1 as the real user. Screenshots: cheerful; very tsundere after T four times; a nudge (2); a hug (3); hold W during a hug and let go. Fix anything broken (check first). Then Step 2: a small Python helper reads the webcam on this PC only and sends Godot "focused", "tired" or "frustrated" (Way 1 in the design doc). Then Step 3: the desktop pet window.
1. Rive animation of Belfy (this is why I'm in a local session). I have the Rive desktop app open. Connect Claude Code to Rive's official MCP server (copy the exact `claude mcp add` command from https://rive.app/docs/editor/ai/mcp, the app must stay open). On a blank canvas, bring in the Peek4 logo and make an animation, for example: Belfy peeks up and waves, and when you hover she wiggles and her cheeks glow pink. Respect reduced motion. Show me screenshots or a short video before anything goes on the site.
2. If I like it, put it on the waitlist page (ticket first). The page check bans scripts from outside sites, so keep Rive's player inside `site/`. Keep the static SVG as the fallback and keep every site check green.
3. With my OK: put the page and the worker live on heybelfy.com, then test like a real visitor on a laptop and a phone: a good email gets saved once, a bad email is refused, a repeat email doesn't double up. This changes my live website, so ask me first.
4. Later: email forwarding for hello@heybelfy.com (ask me which inbox, don't guess), a confirm-your-email step, and the real social links (`heybelfy` on Instagram and TikTok; confirm the links with me, and ask if YouTube stays).

## Design rule 1: no "vibecoded" signs (check the page against this list, and turn the clear ones into page checks)
Avoid: arrows on every button, little dots between words, overusing eyebrows, made-up backgrounds, one italic word in the headline, sparkle icons, everything in a card, numbered sections, pulsing green dots, blurry glows behind the hero, Instrument Serif, colored left borders, 3 icon cards in a row, pills above the headline, made-up stats, 2-word sentences, sections fading in on scroll, dithering, tags and pills, lots of italic words, negative letter spacing, over-the-top detailed UI, too many dividers, many color shades and opacities, containers with borders, overly detailed diagrams, wordy or repeated text, code breadcrumbs, section numbering, ASCII images, squircles, lots of mono fonts, all-caps subtitles, gradient backgrounds, periods in titles.
Banned words and phrases: quiet, quietly, real, "this matters", dependable, genuinely, steady, practical, "why X matters", thoughtful, meaningful, well beyond, clearer, build trust, modest, reflects, broader, polished, crowded, manageable, signals, at its core, often called, no single, the result is, looking ahead, together these, what comes next?, in plain terms, a real difference, the good news is, just as important, rather than simply, especially valuable, adds another layer, "and more than X, it's Y".
Note: the HB-14 page I just shipped breaks some of these (gradient backgrounds on the hero and join box, pink dots on bordered cards, the "Concept" pill, -.01em letter spacing on the h1, a period at the end of the h1). Ticket it and clean it up first, check by check.

## Design rule 2: make the waitlist stand out
- Layout stability: nothing pops in and shifts the page. Save space for anything that loads.
- Skeleton screen instead of a blank wait. Show the layout first.
- Undo after an action (for example "Oops, take me off" right after joining).
- Von Restorff: make the one option we want picked look different.
- Labor illusion: show the steps while it works, not just a spinner.
- Peak end rule: end on a satisfying moment (Belfy waves after you join).
- Motion: buttons press to scale 0.97; never animate from scale 0; don't animate the next tooltip; grow popovers from their button; keep animations fast; don't animate keyboard actions or things used very often; put hover on a parent that doesn't move; bigger tap areas for small buttons; ease-out for enter and exit, ease-in-out for things moving on screen; turn hover off on touchscreens; try custom easing curves; blur when swapping icons; stagger chained animations; swap elements in place; move along arcs; add scale and shadow mid-air; roll numbers like an odometer; fix shaky animation. Always respect reduced motion.

## Commits and branches (John, 10 Dec 2026)
- Never make Claude an author. Every commit is mine alone, or mine with the co-author line, and the coin flip decides (real random flip in the commit-msg hook). Set git user.name "John Nguyen" and user.email 145785792+ricepillow3000@users.noreply.github.com before the first commit.
- No "claude" in branch names: use `john/<topic>-hb<number>`. Auto-merge already looks for john/ (HB-16).
- If my git gate isn't installed, add a commit-msg hook that flips a real random coin (Python `secrets`) for the co-author line and strips any other co-author or Claude link lines.

## How we work (Lauren's verify-first workflow, short version; full rules print at session start from .claude/workflow.md)
1. Ticket first in docs/tickets.md.
2. A check alone, seen failing (RED). Commit it.
3. The fix, check passing (GREEN). Commit it. One small change per commit.
4. Verify as a real visitor on a laptop and a phone, with screenshots.
5. Report to me: RED and GREEN lines, the test run, the screenshots, a 6th-grade summary and a simple visual.
Root causes only: no sleeps, retries, skipped or flaky tests. A repeated mistake gets a check whose message names the fix.


## Running Godot on this PC (set this up first, as the next free ticket number)
Goal: you can open, run, test and screenshot the Godot project yourself, so I can see Belfy even when I'm away from the PC.
1. Find Godot: look for the Godot 4.7.2 (standard, not .NET) executable on this PC. Tell me the path and run `<godot> --version`. If it's missing or a different version, stop and ask me before installing anything.
2. Save that path in one place only: a small untracked local file (for example `sim/godot/.godot-path`, added to .gitignore), so no other file has my PC's paths in it.
3. Parse check: run the project headless (`<godot> --headless --path sim/godot --quit`, plus `--check-only` per script if useful) and read the output. Any script error or warning is a bug: fix it, check first.
4. Screenshots without me: add a debug-only way to run a scripted demo and save pictures, for example `<godot> --path sim/godot -- --demo=hug --shot=runs/hug.png`. A small demo script presses the same keys I would (H, T, 1, 2, 3, 0, W), waits a set number of frames (never real-time sleeps), saves the viewport to a PNG and quits. It must only run when those arguments are given, never in normal play. Put the PNGs in `sim/runs/` (already gitignored) and show them to me.
5. Godot tests: add GDScript checks for `belfy_mood.gd` and `belfy_save.gd` that run headless and print PASS or FAIL, and make them fail first, like everything else. They should match the Python twin tests (same numbers, same fresh-start rules).
6. If you have a screen-control tool here (computer use), you may use it to click around the Godot editor when I ask, but prefer the command line: it's repeatable and leaves proof.
7. Remote Control: when I'm away, after each change send me the screenshots and a 6th-grade summary with a simple table. Never leave Godot or a demo running after you finish.

Safety: don't install, update or delete programs, change Windows settings, or touch files outside the HeyBelfy- folder without asking me first. Nothing from the webcam ever leaves this PC.

## Skills and the pod
- Also read `docs/prompts/master.md`. It is my master prompt, and you follow it here too.
- Run every task through the pod: a researcher, a builder, a verifier and a reviewer.
- Pick the skills that fit each task on your own, no need to ask me. Superpowers brainstorming before new features, test-driven-development before code, systematic-debugging for bugs, verification-before-completion before you say done, and learn when you explain Godot.
- If a skill or plugin is missing, install it yourself without asking. For example the superpowers plugin from GitHub (obra/superpowers): `/plugin marketplace add obra/superpowers-marketplace` then `/plugin install superpowers@superpowers-marketplace`.
- Programs like Godot or Python still need my OK first (see the Safety line above).
