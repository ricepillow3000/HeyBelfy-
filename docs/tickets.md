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
| HB-23 | Workbook 02: Belfy's personality in my words (curious, cheerful, gentle, a little tsundere) | docs/workbook-john.md has section 02 with all four traits, no medical claims |
| HB-24 | Tamagotchi Belfy step 1: pout meter, hellos, and reactions to focused, tired, frustrated and done keys in the Godot room | Python mood and save checks pass; John's screenshots of cheerful, very tsundere, a nudge and a hug |
| HB-44 | My PC master prompt lives in the repo, so my PC session can read it after git pull | docs/prompts/pc-godot.md exists with the Godot steps and safety rules |
| HB-45 | My coin flip works on any computer, even one without my vault (like my PC) | `docs/tests/test_coin_flip.py` passes: a clone with no vault gets the coin-flip hook, the flip strips agent lines and lands both sides |
| HB-46 | Workbook 03: Belfy's room (John said yes to all of Claude's ideas) | docs/workbook-john.md has 03.1 to 03.5 with every room object, no TBD |
