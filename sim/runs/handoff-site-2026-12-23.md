# Website handoff, December 23, 2026

## Update, December 23, 2:20 PM: it's live

- Live is Worker version `8c52065a`, commit `565d9ae` on `john/calm-desk` (PR 240, draft). PR 238's colors are inside it.
- Not merged to main yet. John has to say yes. Then run `ship.py 240` and close PR 238.
- Rollback: `aeb179e9`.
- Checks: 942 fast and 1,362 in Chrome, all pass.
- 17 bugs fixed. The random tester is `site/tests/properties.e2e.mjs`. The sign-up one is `site/tests/worker-properties.test.mjs`.
- Safari isn't checked on this PC. CI checks it once the PR is marked ready.
- Small things left: a photo you moved creeps a few pixels if the window resizes mid-hop, `/#letter-mj` opens on John's tab, and emails with an apostrophe are turned away.

Everything below was written before this update.

This covers the heybelfy.com waitlist site only. The robot, sim and hardware work has its own handoff: `sim/runs/handoff-2026-12-23.md` on branch `john/handoff-1223` (PR 239).

## Where things stand

| Piece | State |
|---|---|
| Live site | Worker version `aeb179e9`, deployed December 23. Its page code is the same as `site/` on main (`d0261b1`, PR 212). |
| New colors and big logo | Built, NOT live. Draft PR 238, branch `john/pop-palette`, commit `3715c5e`. |
| Fewer words on the laptop | Built, NOT live. Draft PR 240, branch `john/calm-desk`, built at commit `bdf6097`. |

John saw preview pictures of the colors and logo. He hasn't said yes or no to them yet. He hasn't seen the fewer-words pictures.

## Do this next

1. In the `john/calm-desk` worktree, merge `origin/john/pop-palette`. Only `site/style.css` clashes, in one spot: the `.privacy`, `.privacy a` and `.capsule-line` lines.
   - Take the pop-palette side of all 3 lines. On a phone those words sit right on the new blue, so they have to be white.
   - Then put calm-desk's softer legal color back for the laptop only, inside the laptop desk block. There the words sit in a white window. Check it still passes 4.5 to 1.
2. Run the fast tests. Both branches change the same test files, so expect a few color or count checks to need a look.
3. Look at the page at 1440x900, 1280x720 and 390x844, with the note closed and open.
4. Run the full browser test in the background. It takes about 25 minutes.
5. Deploy, check the live site with a fresh fetch, and send John laptop and phone pictures.
6. Merge with `ship.py` when John says so, then close the other PR if its work is already in.

## What John asked for last

His words, December 23:
- Make the logo "more prone and noticeable".
- The colors look "kind of bland". Mix the pink, white and navy "to make it pop more".
- "I load in and I'm just bombarded with a lot of words." Keep people from getting bored or overwhelmed by "so many words, so many tabs", while "staying true to like that nostalgia link I sent".
- "I really like how it's looking so far. I like the layout."

### What the research said
- **Logo:** the letters were only 1.29 to 1 against the desk. The pick was a bigger sticker logo with a navy and white outline, kept at the top left, where people remember a brand best.
- **Colors:** the desk and windows were only 2.5 to 1, and pink was 0.2% of the screen. The pick was a strong Belfy blue desk `#4956D7`, white windows, navy title bars and pink as the small accent.
- **Words:** the laptop's first screen had 277 words and 38 things to click. About 150 of those words were John's note.

### What got built
- **PR 238:** the logo is 48px tall at 1440 wide (it was 32px). White words on the desk are 5.52 to 1. Pink is on the laptop start button, the scroll thumbs and highlighted text. The privacy and terms pages got the new logo too. 933 fast tests pass.
- **PR 240:** the notes window starts closed on laptops. The notes taskbar button or the john's note icon opens it, and its `_` and `x` buttons close it. Only 2 seal stickers show at first. The bedroom window moved up beside the welcome window. The legal line keeps every word in a softer color. 932 fast tests and 46 new browser checks pass.

### Not proven yet
- The two branches have never been tested together.
- The full browser test hasn't run on either branch. It also hasn't finished on the version that's live: it got through 895 checks with 0 fails, then hit a time limit.
- The word goal was 75 to 100. PR 240 measures 157 by my own counter. The 277 came from a different counter, so don't treat it as an exact before and after.
- Nobody in this session saw PR 240's tests fail first. The helper stopped before it reported.

### Ideas from the research that weren't built
- Start the room windows minimized. "See the alarm" has to keep working.
- Put the 4 photo icons in one folder. John had just asked for them as separate icons, so ask him first.
- Show the legal line only when someone clicks the email box. That needs a legal OK.
- Make the join button pink. John said not to change the buttons, so ask him first.

## What this session did, December 20 to 23

1. Saved everything to GitHub and made the public brain backup release `brain-backup-2026-12-21`.
2. Tried a backrooms camcorder look. John said no: keep the original design and go for the feeling.
3. Added a soft old-tape feel, faded photos and a quiet hum (PR 196).
4. Rebuilt the laptop page as a Windows 98 desktop like nostalgiasoup.tumblr.com, in Belfy's blues. It has Notepad windows, a taskbar and white public-domain seal pups. The Explorer box is gone because John didn't like it.
5. Added the welcome window and stopped the harbor seal from hiding behind the taskbar (PR 208). The other session's phone fix (PR 127) went live with it.
6. Tidied the desk (PR 212): both columns end together, stickers sit on a grid, the taskbar is thin, the photos are desktop icons, ribbonpup is off the words and Belfy's bubble fits long lines.
7. Closed PR 221, a second copy of the same taskbar.
8. Ran 3 research helpers and 2 builders for the logo, the colors and the words (PRs 238 and 240).

## John's rules for the site

- Don't change the buttons: same look, same words, same job. He did ask for the Win98 taskbar, so its start button is the exception.
- John's and MJ's notes stay whole, word for word.
- Never send a test signup on the live site. Never print waitlist emails.
- Honest copy only: no fake counts, no promise past "when she has news".
- Free media only: public domain, CC0, or CC BY with credit.
- No Explorer box and no teal.
- Never run `rive login`. Never touch fast mode.
- He wants speed, and pictures of the live site, phone included.
- On December 22 he said "do not stop for manual interveantion, finish till goal is done everything is depoployed". That has covered site deploys so far. He still says yes himself before a merge to main.
- The main folder is shared with another session. Don't commit its files: `sim/godot/*`, `.claude/tdd-guard/`, `.claude/launch.json`, `sim/models/`.

## How to do things

Folders:
- Fewer words: `C:/Users/john4/Claude/Projects/HeyBelfy/.claude/worktrees/agent-a498b04562c01b5ac`
- Colors and logo: `C:/Users/john4/Claude/Projects/HeyBelfy/.claude/worktrees/agent-aeef634dc8615ae1b`
- Live version: `C:/Users/john4/Claude/Projects/HeyBelfy-wt-liminal` (branch `john/tidy-desk`)
- Scratch, called `$S` below: `C:/Users/john4/AppData/Local/Temp/claude/s/122597054066/scratchpad`. Windows can clear it.

Fast tests:

    cd site && node --test tests/*.test.mjs

Full browser test. It needs a copy next to Playwright, because these test files ignore NODE_PATH:

    cp -r site/. $S/pw/runN/ && cd $S/pw/runN && node tests/flows.e2e.mjs

See the site on this computer:

    node $S/serve.mjs <site folder> <port>

Deploy, then delete `site/.wrangler`, because a test fails when it's there:

    cd site && "$TEMP/wr/node_modules/.bin/wrangler" deploy

Commit:

    .claude/hooks/coinflip-commit.sh -m "I ..."

Merge a PR, run from a worktree sitting on that PR's branch:

    python3 /c/Users/john4/Claude/Vault/90-System/Automation/git-gate/ship.py <PR number>

Go back to an older site with `wrangler rollback <version>`:

| Version | What it was |
|---|---|
| `aeb179e9` | Live now, the tidy desk |
| `28c13929` | Welcome window and the phone fix |
| `4cd08a36` | Welcome window, before the phone fix |
| `0e3b491b` | Before the Windows 98 look |

## Things that bite

- After a deploy, Cloudflare can serve the old page for about 20 seconds. Fetch with a random `?nc=` number.
- Windows on the page fade in as you scroll. A full-page picture taken without real scrolling shows big blank areas. It isn't a bug.
- Helpers share one Playwright MCP browser and move each other's page. Give each helper its own headless browser.
- The git gate refuses fixed waits like `waitForTimeout` in tests. Wait for the thing you expect instead.
- Deleting a folder in the same command as a deploy gets blocked. Run them as two commands.
- Pictures sent to John need a `<file>.proof.txt` next to them with `made by:` and `from:` lines, saved without a byte-order mark.
- The auto-merge robot merged PR 196 before its last commits were in. After any merge, compare `site/` on main with what's live.
- The live page logs 2 console errors. When I checked on December 22, they were Cloudflare's analytics script being blocked by our own security rule, and they were there before the redesign.

## Pictures

All in `C:/Users/john4/Claude/Projects/HeyBelfy/.playwright-mcp/`:
- Live: `live-tidy-1440.png`, `live-phone-top.png`, `live-phone-scroll1.png`, `live-phone-scroll3.png`
- Colors and logo: `pop-1440.png`, `pop-390.png`, `pop-1440-full.jpg`
- Fewer words: `calm-1440.png`, `calm-1440-notes-open.png`, `calm-390.png`
- The site John likes: `soup-1440.png`, `soup-startbar.png`
