# HeyBelfy tickets

Each ticket: a check that fails first (RED), then the fix (GREEN).

| ID | What | Done when |
|----|------|-----------|
| HB-1 | Repo setup: my workflow, rules and auto-merge test | `python3 -m pytest .github/scripts` passes |
| HB-2 | Reality check + 30-day plan | Every big claim has a number and a source; page published for my co-founder |
| HB-3 | Workbook draft ideas (sections 01-18) | Every section has starter ideas marked as drafts for me to rewrite |
| HB-4 | Waitlist landing page | Email signup works on a laptop and a phone, bad emails are refused, signups are saved; screenshots |
| HB-5 | First digital Belfy: blank room + learning to move | Trained Belfy reaches the goal far more often than random moves; Godot room opens |
| HB-6 | Week-by-week roadmap: learn Godot while building Belfy | Every week is a Monday in order with Learn/Build/Done when/Post; test passes |
| HB-7 | Week of 7 Dec: Godot editor tour, fly Belfy, change her color and the room | Screenshot of my changed room |
| HB-8 | 90-day checklist with proof for every ticked box, plus a README | Progress count matches the boxes; ticked boxes point to real files |
| HB-9 | Auto-merge gate runs HeyBelfy's own checks, not the old website ones | Gate passes on GitHub |
| HB-10 | Use our real domain heybelfy.com on the waitlist | Email is a tappable link; worker routed to heybelfy.com/api/* |
| HB-11 | Friendly, simple writing with no em dashes everywhere | Test and auto-merge both catch an em dash |
| HB-12 | Room Size slider in Godot, Belfy shows up in the middle in the editor, docs say Godot 4.7.2 | Drag the slider: floor, walls, camera and nest all follow, and Belfy stops at the new walls; John checks it in Godot |
| HB-13 | Clean up the logo so nothing looks eyeballed: face lined up, one light, tidy colors, nothing just touching the edge, still clear when tiny | brand/tests pass; before and after pictures |
| HB-14 | Refresh the waitlist page: new Peek4 logo, navy, white and pink glossy look, companion wording (comfort, study buddy, check-ins, alarms, set her up your way), no medical claims | site tests pass; laptop and phone screenshots for John before anything goes live |
| HB-15 | Make the WAITLIST save box in Cloudflare and put its real id in wrangler.toml | The site check finds a real id, not the placeholder; the box shows up in Cloudflare |
| HB-16 | Auto-merge runs on john/ branches, no claude in branch names | `python3 -m pytest .github/scripts` passes; a john/ PR merges itself on GitHub |
| HB-17 | My own workbook answers, starting with 01 (vision) and 18 (founder alignment) | docs/workbook-john.md has my words for 01 and 18, no TBD left in 18, companion wording, no medical claims |
| HB-18 | My workflow files match the vault again (PR #10) | Workflow files match the vault copy |
| HB-19 | My waitlist page feels like a little desktop (PR #13) | site tests pass; laptop and phone screenshots |
| HB-20 | Skipped, never used | Nothing to do |
| HB-21 | My waitlist looks like an old 90s computer (PR #14) | site tests pass; laptop and phone screenshots |
| HB-22 | Seal newspaper cutouts taped all over my waitlist (PR #15) | site tests pass; laptop and phone screenshots |
| HB-23 | Workbook 02: Belfy's personality in my words (curious, cheerful, gentle, a little tsundere) | docs/workbook-john.md has section 02 with all four traits, no medical claims |
| HB-24 | Tamagotchi Belfy step 1: pout meter, hellos, and reactions to focused, tired, frustrated and done keys in the Godot room | Python mood and save checks pass; John's screenshots of cheerful, very tsundere, a nudge and a hug |
| HB-25 | My desk looks less AI and more handmade (PR #19) | site tests pass; laptop and phone screenshots |
| HB-26 | Belfy blue with heyclicky style pills (PR #21) | site tests pass; laptop and phone screenshots |
| HB-27 | A note from me with my photo before the waitlist (PR #22) | site tests pass; laptop and phone screenshots |
| HB-28 | A readme that explains Belfy in five short lines (PR #23) | Readme test passes |
| HB-29 | Desk pieces fade up one by one when the page opens (PR #24) | site tests pass; laptop and phone screenshots |
| HB-30 | Belfy's moods in Rive, she blinks and pouts (PR #25) | brand tests pass; screenshots |
| HB-31 | Belfy's Rive moods live in the hero window (PR #32) | site tests pass; laptop and phone screenshots |
| HB-32 | Seal clippings rip off and retape in Rive (PR #29) | brand tests pass; screenshots |
| HB-33 | Desk toys react in Rive when you grab them (PR #28) | brand tests pass; screenshots |
| HB-34 | Desk toys come alive in Rive on the page (PR #34) | site tests pass; laptop and phone screenshots |
| HB-35 | Little pixel seals and ocean waves in Rive (PR #33) | brand tests pass; screenshots |
| HB-36 | Seal clippings rip off and go anywhere on the page (PR #35) | site tests pass; laptop and phone screenshots |
| HB-37 | Timed every poke on my site, wrote a playtest sheet (PR #38) | docs/tests/test_fun_proof.py passes |
| HB-38 | Retro pixel dot grid in Belfy blue (PR #30) | site tests pass; laptop and phone screenshots |
| HB-39 | Pixel seals and the ocean come alive on the page (PR #37) | site tests pass; laptop and phone screenshots |
| HB-40 | A little sound for everything on my desk (PR #36) | site tests pass; listening sheet |
| HB-41 | Rive canvases refit when screen sharpness changes (backlog) | A check fails on a dpr switch first, then passes |
| HB-42 | Two small test gaps from the HB-37 review (backlog) | Each gap fails a planted break first, then passes |
| HB-43 | No shadows on my windows, toys and clippings (PR #39) | site tests pass; laptop and phone screenshots |
| HB-44 | My PC master prompt lives in the repo, so my PC session can read it after git pull | docs/prompts/pc-godot.md exists with the Godot steps and safety rules |
| HB-45 | My coin flip works on any computer, even one without my vault (like my PC) | `docs/tests/test_coin_flip.py` passes: a clone with no vault gets the coin-flip hook, the flip strips agent lines and lands both sides |
| HB-46 | Fix my ticket list: every HB number has a row, each used once | `docs/tests/test_tickets.py` passes |
| HB-47 | Godot runs on my PC by command: Belfy's mood and save checks in Godot, a demo robot that presses keys and saves pictures, Godot files keep Mac line endings on Windows | `res://tests/test_mood.gd` prints ALL PASS; `sim/python/tests/test_line_endings.py` passes; demo pictures of cheerful, tsundere, nudge, hug and takeover with a readable HUD |
| HB-48 | Workbook 03: Belfy's room (John said yes to all of Claude's ideas) | docs/workbook-john.md has 03.1 to 03.5 with every room object, no TBD |
| HB-49 | Workbook 04: Belfy's voice is just humming (John's pick) | docs/workbook-john.md has 04.1 to 04.5, hums only, no seal noises or words |
| HB-50 | Workbook: Nezuko-style hums that never get annoying (04), and phone-free mornings (12) | docs/workbook-john.md has the no-nonstop hum rule in 04 and 12.1 to 12.5, with a hum as the win sound |
| HB-51 | My master prompt lives in the repo, and my PC session picks and installs skills on its own | docs/prompts/master.md matches my master prompt; pc-godot.md points to it and says how to install missing skills |
| HB-52 | Workbook 13: quests, routines and app in my words (learns my life, hum Pomodoro, a hum per quest, app later) | docs/workbook-john.md has 13.1 to 13.5, no TBD, nothing leaves the device |
| HB-53 | Workbook 12.1: my real morning (about 15 minutes of scrolling, then often back to sleep) | docs/workbook-john.md 12.1 has my numbers, nothing left unanswered |
| HB-54 | Workbook 05: Belfy's brain, memory and limits (camera on, no camera light) | docs/workbook-john.md has 05.1 to 05.5, says the camera is on by default with no light, 13.1 points to 05.5 |
| HB-55 | Workbook 06: how Belfy learns (sim first, face data stays on her, locked safety limits) | docs/workbook-john.md has 06.1 to 06.5, says face data is never shared and the limits are locked |
| HB-56 | One master prompt for a local session: what we did, how to work agentically with skills, and my original prompt | docs/prompts/local-session.md has every part and my master prompt word for word |
| HB-57 | Belfy can see her bed up close, so she lands instead of spinning next to it | `sim/python/tests/test_env.py` close-up check passes; trained success 100% on seeds 0, 1, 2 |
| HB-58 | Level 2: boxes in Belfy's room and 8 feelers so she can sense them | `sim/python/tests/test_env.py` box and feeler checks pass; trained Belfy beats random in the boxed room |
| HB-59 | Godot's room gets the 3 Level 2 boxes (solid) and the same 21 feeler numbers as Python | `sim/godot/tests/test_obs.gd` prints ALL PASS and `test_godot_fixtures_are_fresh` passes |
| HB-60 | Belfy's trained brain flies her in Godot: key B, a JSON export from Python, and the same move picks on both sides | `sim/godot/tests/test_brain.gd` prints ALL PASS, `test_export_refuses_wrong_input_size` passes, and `--demo=brain` lands from 5 starts in under 400 steps |
| HB-61 | Belfy's first real body: made in Blender, shown in Godot with flapping fins | `sim/godot/tests/test_body.gd` and `sim/python/tests/test_blender_body.py` pass |
| HB-62 | One command makes gallery clips of Belfy (planned in docs/superpowers/plans/2026-12-11-godot-sim.md, row added late) | see its own PR |
| HB-63 | Gentle flying: more practice and a path map that skips gaps she can't fit (row added late, work on its own branch) | see its own PR |
| HB-64 | An exam tool that grades Belfy on new rooms (merged in #62, row added late) | see #62 |
| HB-65 | New waitlist look: a bent CRT screen, pixel rooms with pixel Belfy, the Rive toys, seals and tape clippings back, and a safe join form | `site/tests/*.test.mjs`, `site/tests/flows.e2e.mjs` (all flows pass) and `docs/tests` pass |
| HB-66 | The waitlist is live on heybelfy.com: one worker serves the page, www too, and sign-ups are limited to 5 a minute per person | `site/tests/go-live.test.mjs` and the 429 checks in `site/tests/worker.test.mjs` pass; `wrangler deploy --dry-run` lists no private files |
