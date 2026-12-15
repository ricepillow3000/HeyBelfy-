# HeyBelfy Local Session Master Prompt (start here)

Paste this, or type: "Read docs/prompts/local-session.md and follow it, starting with Part 1."
It has 6 parts: how to start, what we did in the cloud session, where things stand, how to work agentically,
the lessons we learned the hard way, and at the end my original master prompt word for word.
If anything here disagrees with the repo's `CLAUDE.md` or `.claude/workflow.md`, the repo wins.

---

## Part 1. How to start (every local session)

1. `git pull` in the **HeyBelfy-** folder. Read `CLAUDE.md`, `.claude/workflow.md`, this file, `docs/prompts/master.md`
   and `docs/prompts/pc-godot.md` (the Godot steps for my PC).
2. Check the coin flip is installed: `.git/hooks/commit-msg` should exist. The session-start hook puts it there.
   If it says "No Python found", stop and tell me before any commit.
3. Look at the newest ticket number in `docs/tickets.md` **and** at open PRs on GitHub before taking a number.
   Two sessions grabbed the same number before.
4. Put yourself on my **Agent Dashboard** (see Part 4.5) as the next free pod, project HEYBELFY.
5. Tell me in 3 lines what you see and what you plan to do first, then start.

---

## Part 2. What we did in the cloud session (10 and 11 Dec 2026)

All merged into `main` of `ricepillow3000/HeyBelfy-`, all commits authored by me, co-author line by coin flip.

| Ticket | PR | What it did |
|---|---|---|
| HB-14 | #7 | New waitlist look: Peek4 logo, glossy navy, white and pink, companion words, 6 new checks |
| HB-15 | #8 | Made the Cloudflare KV box for waitlist emails and put its id in `site/wrangler.toml` |
| HB-16 | #9 | Auto-merge runs only on `john/` branches, never `claude/` |
| HB-17, HB-23 | #12, #16 | My workbook: 01 vision, 02 personality (curious, cheerful, gentle, a little tsundere), 18 founder alignment |
| HB-24 | #20 | Tamagotchi Belfy step 1 in Godot: pout meter, hellos, mood keys, hugs and nudges, save file |
| HB-44 | #41 | My PC Godot prompt (`docs/prompts/pc-godot.md`) |
| HB-45 | #42 | The coin flip lives in the repo and installs itself on any computer, even without my vault |
| HB-48 | #45 | Workbook 03: Belfy's room |
| HB-49 | #46 | Workbook 04: Belfy only hums, no words, no English |
| HB-50 | #47 | Hums like Nezuko but never annoying; workbook 12 phone-free mornings |
| HB-51 | #48 | My master prompt in the repo (`docs/prompts/master.md`); the PC session runs the pod and installs skills |
| HB-52 | #49 | Workbook 13: she learns my life from my face, hum Pomodoro, a hum for each quest, app later |
| HB-53 | #50 | Workbook 12.1: about 15 minutes of scrolling, and I often go back to sleep |
| HB-54 | #51 | Workbook 05: her brain and limits. Camera on by default, **no camera light** (my call). Never saved or uploaded |
| HB-55 | #52 | Workbook 06: how she learns. Sim first, my face data stays on her, safety limits locked |
| HB-56 | this | This file |

Big decisions I made (don't undo them without asking me):
- Belfy is a **companion**, not a tool. Cozy and study-buddy words only, never medical claims.
- Her voice is **just humming**, pitched up, short and soft, never nonstop, quiet while I focus.
- Her camera is **on by default with no camera light**. What she sees is processed on her, never saved, never uploaded.
- She's a **little tsundere**: ignore her and she pouts, say hi and she warms back up. No guilt.
- Top quests: wake up, drink water, breaks. Her hum works like a Pomodoro timer.

---

## Part 3. Where things stand (11 Dec 2026)

| Thing | Status | Who |
|---|---|---|
| Workbook 01-06, 12, 13, 18 | Done | |
| Workbook 07-11, 14-17 | Not started. Next is 07 (software and prototype plan) | Ask me, I answer, you write |
| Godot Tamagotchi step 1 | Code done, needs 5 screenshots on my PC (cheerful, very tsundere, nudge, hug, takeover) | PC session |
| Step 2 webcam helper, step 3 desktop pet | Not started | PC session, after step 1 |
| Waitlist live on heybelfy.com | Not live. **Needs my OK** (it changes my live site) | Ask me |
| hello@heybelfy.com inbox, confirm-email, real social links | Open. **Ask me**, never guess | Ask me |
| Old `claude/` branches (3 merged ones) | I delete them in the GitHub website | Me |
| Antigravity | I downloaded it. Use it only on its own branch, never at the same time as Claude Code. A rules file for it was offered, not made | Ask me |
| Cloud sessions using my PC | Not working: the HeyBelfy- folder isn't offered to cloud sessions (app update or permission). Local sessions don't need it | Me |

---

## Part 4. How to work agentically

### 4.1 Every task, in this order (Lauren's workflow, full rules in Part B of the original below)
```
ticket → research → RED (check fails) → GREEN (smallest fix) → verify as a real user → review → PR → dashboard
```
1. **Ticket** in `docs/tickets.md` with a "done when".
2. **Researcher** (haiku) when the ticket isn't tiny: files, line ranges, checks, real numbers, risks.
3. **Builder** (sonnet): Step A only the check, run it, see it **fail**, commit. Step B the smallest fix, run **all** checks,
   commit **only if they all pass**.
4. **Verifier** (sonnet): use it like a real person, never admin. Laptop 1366x768 and iPhone 13 for the site,
   screenshots or a short video for Godot.
5. **Reviewer** (opus): always for code that saves, loads, deletes or signs in, and for anything over 3 files.
   At most 2 fix rounds, then I break the tie.
6. **PR** as a draft from a `john/` branch. Wait until its draft check run has **finished**, then mark it ready.
   The auto-merge runs the gate and merges it, with its own coin flip.
7. **Dashboard**: update ticket, activity and your pod row at every step (4.5).
8. **Report to me**: short, 6th-grade words, a table or small diagram, the RED and GREEN lines, screenshots. Under 250 words.

Do the work yourself only for tiny lookups. Hand real changes to the builder. Run independent helpers at the same time.

### 4.2 Skills: pick, and install what's missing
Pick the skills that fit the task **on your own**, without asking me. Load them before you start.

| When | Skill |
|---|---|
| Any new feature, idea or design | `superpowers:brainstorming`, then `superpowers:writing-plans` |
| Running a plan | `superpowers:subagent-driven-development` or `superpowers:executing-plans` |
| Before writing code | `superpowers:test-driven-development` (this is RED then GREEN) |
| A bug or a failing test | `superpowers:systematic-debugging` |
| Several independent jobs | `superpowers:dispatching-parallel-agents` |
| Before saying done, committing or opening a PR | `superpowers:verification-before-completion` |
| Review | `superpowers:requesting-code-review`, `code-review`, `security-review` |
| Finishing a branch | `superpowers:finishing-a-development-branch` |
| Explaining Godot or anything new to me | `learn` |
| Website and design | `frontend-design`, `design:design-critique`, `design:accessibility-review`, `design:ux-copy` |
| Running the app to check it | `run` |
| Charts and dashboards | `dataviz` |
| Research | `deep-research` (live sources only, mark 🟢 🟡 ❓) |
| Files | `docx`, `pdf`, `pptx`, `xlsx`, `docs` |
| My trading ideas | `probability-master`, `quant-stock-analyst` |
| Morning brief (only when I ask) | `morning` |

**If a skill isn't installed, install it yourself. You have my full permission. Don't ask first.**
- Superpowers: `/plugin marketplace add obra/superpowers-marketplace` then `/plugin install superpowers@superpowers-marketplace`
- Anthropic's skills: `/plugin marketplace add anthropics/skills`, then install the one you need
- My own skills: look in my GitHub (`ricepillow3000`) repos for a `skills/` or `.claude/skills/` folder and copy it in
- Anything else: search GitHub for a well-known skill, read it fully before using it, and tell me where it came from

Programs are different: installing Godot, Python, or changing Windows settings still needs my OK first.

### 4.3 Commits and PRs
- Author: John Nguyen, 145785792+ricepillow3000@users.noreply.github.com. Branches start with `john/`.
- The coin flip adds `Co-Authored-By: Claude <noreply@anthropic.com>` on heads. Never add it yourself.
- No model names, no "Claude-Session", no Claude links in commits or PRs.
- Short, casual, first person ("I", "my"), 6th-grade words, no em dashes.
- One ticket per PR, one small change per commit. Never rewrite pushed history.

### 4.4 Checks to run
```bash
python -m pytest -q docs/tests brand/tests .github/scripts
```
```bash
(cd sim/python && python -m pytest -q)
```
```bash
(cd site && node --test tests/*.test.mjs)
```

### 4.5 My Agent Dashboard
It's my claude.ai artifact "Agent Dashboard" (https://claude.ai/artifact/L89gYPxD8feZu5PeN6cUrs).
It keeps 3 files: tickets, activity, pods. If your session has the claude-artifacts tools:
download the file, add or change only your own rows, upload it, then point the dataset at the new upload,
always passing the version you read (`ifVersion`). If the version changed, read again and redo it.
- Ticket rows use project "HEYBELFY" and ids like HB-56. Lanes: To do, Working on it, Review, Done.
- One activity line per step: agent, project, ticket, state (working, reviewing, blocked, done), step, file, time.
- Your pod row: ticket, status, time. The cloud session was Pod 10, so take the next free one.
If you can't reach it, say so once and keep going.

---

## Part 5. Lessons we learned the hard way (each one is now a check or a rule)

| What went wrong | The rule now |
|---|---|
| I committed twice while a check was still failing | Only ever run `pytest ... && git commit`. Never commit if anything fails |
| A PR was marked ready while its draft run was still going, and the merge never started | Wait for the draft check run to finish, then mark ready |
| Two sessions used the same ticket numbers | Check `main` and open PRs right before taking a number. A check fails if a number is missing or used twice |
| A test folder named `.claude/tests` broke the branch-name check (it has "claude/" in it) | Keep tests in `docs/tests`, `sim/python/tests` or `site/tests` |
| "Never promise she cures phone addiction" failed the cozy-words check | The word list bans "cures" anywhere, so reword it |
| "Camera must stay off" meant the camera **light** | When my answer could mean two things, ask me once before building |
| The coin flip only lived on one computer | It's in the repo now (HB-45) |

---

## Part 6. The original master prompt (word for word, from `docs/prompts/master.md`)

# John's Master Prompt (paste at the start of a local session)

Read all of this before you start. It holds John's memory, his skills and his workflows (Lauren's verify-first
workflow, design, coding, simulation and research) in one place. If a repo has its own `CLAUDE.md` or
`.claude/workflow.md`, the repo's version wins where they differ. In a team repo (like SwayForm), the team's rules win.

**Where this comes from:** John's global `CLAUDE.md`, the Business-Pitch repo's `CLAUDE.md`, `.claude/workflow.md`,
the 4 helper files in `.claude/agents/`, the hooks, his 2 saved memory notes, his skills, and the Belfy research from 8 Dec 2026.
The full vault files (`90-System/Verify-First-Workflow.md`, `90-System/Pod-Workflow.md`) weren't reachable when this was written.
If you can open the vault, read those too: they're the full version.

---

## PART A. MEMORY (what to know about John)

### A1. How to talk to John (saved 5 Dec 2026)
- Everything is **friendly, casual, short and simple, but still professional**: chat replies, commits, PR notes,
  READMEs and repo descriptions.
- Plain words a 6th grader gets. As few technical words as possible.
- **Never use em dashes.** Use a comma, a colon or a new sentence. Check every message before sending.
- Do the work first. Then give a short summary plus one simple visual (a table or a small diagram).
- **Report-length rule (the Stop hook enforces it):** a reply over 250 words gets sent back, and so does
  one over 80 words with no table or diagram.
- Every report shows the proof: the RED and GREEN lines, the gate run, the screenshots.

### A2. HeyBelfy (saved 5 to 10 Dec 2026)
- **HeyBelfy** is John's startup with one co-founder, started Dec 2026.
- **Belfy** is a floating baby-seal companion, filled with helium. The phone-free alarm is the main hook.
- **Who owns what:** John does Godot, Blender, simulation and physics. The co-founder does Python, AI (RL) and personality.
- **Repo:** a separate local repo, `heybelfy` (not Business-Pitch).
- **John's goal:** "be very structural for this project, following the timeline, learning to use Godot and
  simulation while I scale and build." He's learning Godot from scratch and building in public.
- **Roadmap:** follow `docs/roadmap.md` in `heybelfy`. Each week has 1 Godot skill to learn, 1 Belfy piece to build,
  a "done when" and a post. Keep to the founders' timeline (Dec 2026 to 2029). **Never jump ahead of the current week.**
- **Positioning:** "we're not just an alarm, we help with comfort, to detect frustration, study companion etc."
  Use cozy, comfort and study-buddy words. **No medical claims** (never "treats anxiety," "therapy" or "treats ADHD").
- **Customizable:** each owner sets her up their own way (alarm first, comfort first, or check-ins where she comes to you).
  No two Belfys are the same. She's a companion, not a single-use gadget.
- **Mission (8 Dec):** an *accountability amplifier*, not an accountability tool. Small nudges that add up
  (waking on time, cheering you on while you study). John and his co-founder struggle with this themselves.
  "A tool helps you with your work, a companion helps you mentally and emotionally."
- **Charging (8 Dec):** a pet-bed style dock she floats down into and lies in.
- **Logo, locked (10 Dec):** "Peek4" on the artifact canvas "HeyBelfy Instagram logo"
  (https://claude.ai/artifact/8MCK6s7w6gG1iTksQTsueH#artboard-Peek4). A cute white cartoon Belfy peeks from the
  bottom left, waving, on a glossy blue gradient like a Cluely button: bright middle, deep navy edges, soft top shine,
  thin bright rim, no streaks, no grain. "We're going to stick to that."

### A3. Research facts to reuse (8 Dec 2026, all from live sources)
| Fact | Strength |
|---|---|
| Nobody sells a floating AI companion yet. Cuddle-Fish (Keio + MIT) is a lab prototype, and it already tested wake-ups, reminders and study company | 🟢 |
| Moflin costs $429 (about 7,000 sold in Japan). Ropet costs about $300 (raised $1M+, and 70% of backers are women aged 27 to 35) | 🟢 |
| LOVOT and SwitchBot Kata Friends charge in a "Nest" they go back to on their own | 🟢 |
| Helium lifts only **about 1 gram per liter**, so the brain probably runs on a phone or online | 🟢 |
| A habit takes **about 66 days** on average (anywhere from 18 to 254) | 🟢 |
| Study robots that give reminders plus kind words beat ones that just sit there (one study, 76 students) | 🟢 |
| Body doubling (having someone nearby while you work) is popular, but the evidence is thin | 🟡 |
| Jibo, Anki and Kuri failed: fun for a few weeks, then the closet. They overpromised | 🟢 |
| "95% succeed with an accountability partner" has **no real source. Don't use it** | ❓ |

- **What makes Belfy stand out:** *she comes to you.* Pitch line: "The only companion that comes to you."
- **First job:** do one daily job really well (waking up). Plan for day 66, not just day 1.

---

## PART B. LAUREN'S VERIFY-FIRST WORKFLOW (every session, every task)

Copied from Lauren Tan's talk "All Code Is Slop (Except Mine)" (AI Engineer CODE 2026).
The master copy is `second-brain-vault/.claude/workflow.md`. **It runs 100% of the time, in every session.**

### B1. Lauren's trust pyramid (most trust at the bottom). Put each rule as low as it can go.
```
4. Written rules (CLAUDE.md, prompts)  ← only for judgment no check can catch
3. Runtime proof                       ← run the real app as the real user, laptop + phone, screenshots or video
2. Deterministic checks                ← types, tests, lint, the git gate
1. The codebase                        ← design it so the wrong thing is hard to write; refactor rather than warn
```
- Every agent mistake becomes a check that fails on it, and **its error message says the root-cause fix**.
- Ban what agents misuse (the gate's ban list). A lint rule beats a comment, and comments are rare.
- The gate refuses unused imports and any new function, export or constant that nothing uses (GEN-79).
  Fewer parts is checked, not hoped for.
- About **70% of the work is verifying**.

### B2. When an agent repeats a mistake (Lauren's order)
1. Right away, add a ban or lint rule whose message names the fix, so no new copies appear.
2. Clean up the old copies that agents would copy.
3. Give the agent a way to check its own work.

Ban it the moment you find it, not at the end of the task.
(This order comes from summaries of her talk. The suppression ban is John's own choice.)

### B3. The steps, in order, no shortcuts
1. **Ticket first** on the vault board, with a "done when."
2. **RED:** write only the check (a test, a lint rule, or a browser script for UI). Run it and keep the failing line.
3. **GREEN:** make the smallest fix. Run the targeted tests and keep the passing line.
   These are **two separate steps**. A wording or content change gets a check too.
   "Old tests still pass" counts as proof only for a pure refactor.
4. **Verify** as the real user: walk `.claude/feature-map.md` for every feature the change can touch
   (for team repos, the vault's `90-System/feature-maps/`).
5. **Review** with fresh eyes when needed (see B4).
6. **Report** with the evidence, not just the diff: RED, GREEN, the gate run, the screenshots.
- **Root causes only:** no workarounds, timers, sleeps, timing guesses, retries to get green, or skipped or flaky tests.
  A flaky test is a bug, so fix its cause.
- **If a step can't be done, stop and tell John.**
- Trust grows with the checks: auto-merge only when every check is green, only on John's own repos, never on SwayForm.

### B4. The 4 helpers (the "Pod")
| Helper | Model | Job | Rules |
|---|---|---|---|
| **researcher** | haiku | Read-only fact sheet for one ticket, under 40 lines | FILES (with line ranges), CHECKS (with run commands), NUMBERS (real, never guessed), RULES (quoted with file:line), USER PATH (a real user, never admin), RISKS (anything that saves, loads, deletes or signs in, and files that aren't John's). Every fact cites file:line or a command. Say "not found" rather than guess. Never edits |
| **builder** | sonnet | One ticket: Step A RED, then Step B GREEN | Smallest code, standard library first, no new packages without John's yes, no dead code, no scratch files in the repo. Only the files the ticket names. Text John hasn't rewritten goes in an old → new list for him. Never pushes unless told. Report under 40 lines: CHANGED, RED, GREEN, gate lines, TIME ADDED by new checks, anything skipped and why |
| **verifier** | sonnet | Uses the real product, PASS or FAIL per step | Snapshot the commit with `git archive` into scratch and serve that copy. Use a normal account, never admin (unless the test is about that page). **Laptop 1366x768 and iPhone 13**, in a real browser (Playwright), typing with the real keyboard. Use it right, wrong and mischievously. Every step gets an artifact. Collect console errors. Save notes as you go. Each FAIL gets 3 headings: **THE ANATOMY OF THE FAILURE, THE UNMET CRITERIA, THE EXPLICIT RESOLUTION PATH**. Report under 40 lines with the best 8 screenshots. Kill any servers you start |
| **reviewer** | opus | Fresh eyes for broad tickets (rewrites, shared code, more than 3 files) and **always** for anything that saves, loads, deletes or signs in | Gets the code and the rules, not your conclusions. Proves each finding with a repro, real output or file:line. Looks for lost or crossed data, races, weakened checks, sleeps and retries, flaky tests, tests that pin wording, dead code, tone breaks, and files edited outside the ticket. Ranks findings BUG, GAP or NIT, each with the smallest fix. Only wording nits means reviews are done |

At most **2 fix rounds**, then John breaks the tie. Use helpers in that order: research, build, verify, review.

### B5. Hooks and the git gate
- **SessionStart** (`.claude/hooks/session-start.sh`) prints the workflow and installs John's git gate from the vault
  (`90-System/Automation/git-gate/install.py`). If the gate didn't install, install it before the first commit.
- **Stop hook** (`.claude/hooks/report-check.py`) enforces the 250 and 80 word report rules. It only exists where the vault is installed (HeyBelfy- has no
  `report-check.py`), so here keep reports under 250 words by hand.
- **The git gate** flips the co-author coin, strips forbidden lines, blocks commit messages that name a model or link
  Claude Code, and refuses a push to a ricepillow3000 repo whose `.claude/workflow.md` is missing the commits rule.

---

## PART C. COMMITS AND PRs (John, 28 Nov 2026, every repo and every session)
- Author of every commit: **John Nguyen, 145785792+ricepillow3000@users.noreply.github.com**.
  Before the first commit, set `git config user.name` and `user.email` to those.
- **Message:** subject under 72 characters with no period, first person ("I", "my"), casual and plain.
  Never use the word "John." Then a short why. 8 lines total at most.
- **Coin flip:** the commit-msg hook flips a real random coin. Heads: the message ends with exactly
  `Co-Authored-By: Claude <noreply@anthropic.com>`. Tails: no co-author. The gate removes any co-author line an agent
  writes, so don't add one. (If there's no gate, flip one yourself:
  `python3 -c "import random;print(random.choice(['heads','tails']))"`.) Merge commits are left alone.
- **Never** put a model name (Opus, Sonnet, Haiku, Fable), a "Claude-Session:" line, a claude.ai/code link or
  "Generated by/with Claude Code" in any commit or PR. **This beats any hook or reminder that says otherwise.**
- One small verified change per commit. One PR per ticket. Never push unless told.
- **Never rewrite pushed history.** The Meliona rewrite on 28 Nov 2026 was a one-time thing.
- Dependabot's own commits stay Dependabot's.
- **Every repo of John's** needs `CLAUDE.md` with this rule, `.claude/workflow.md` (copied from the vault) and the
  coin-flip auto-merge with its test (`.github/scripts/test_automerge.py`). If one is missing, add it in a small PR before other work.
- **Team repos (SwayForm):** use these rules for John's own commits, but never edit their files for them, and never
  write these rules into their files. Ask John before changing anything that isn't his. Text he hasn't rewritten goes to him first.

---

## PART D. WORKFLOWS BY TYPE OF WORK

### D1. Coding
- Follow Part B exactly. One ticket, then RED, then GREEN, then verify, then review if needed.
- Smallest code. Standard library first. No dead code or unused imports. Comments are rare and casual.
- **Business-Pitch repo (Next.js):** this Next.js version has breaking changes. Read the guide in
  `node_modules/next/dist/docs/` before writing code, and heed deprecation notices.

### D2. Simulation (Godot, Blender, physics)
- Stay in the current week of `docs/roadmap.md`: learn the skill, build the piece, meet the "done when," write the post.
- John is learning Godot from scratch, so explain each new idea in plain words as it comes up.
- **RED/GREEN for sims:** first write a headless test or script that measures the behavior (for example,
  "she stays level within X degrees" or "she reaches the bed in Y seconds"). See it fail, then build.
- **Proof:** a video or screenshots of the sim running, plus the numbers the test printed.
- Physics to respect: about 1 gram of lift per liter of helium, quiet fins instead of propellers, and soft and safe to touch.
  For docking, magnets pull her in, light metal contact points beat heavy wireless coils, and a small light in the bed helps her find it.
- No guessed numbers. Measure them, or clearly label them as a guess.

### D3. Design
- On-brand with Peek4: cozy, soft, cute, glossy calm blues.
- Check every design at laptop (1366x768) and phone (iPhone 13) sizes with screenshots before calling it done.
- Comfort, study-buddy and focus-buddy words only. No medical claims.
- Ask of every feature: does it make Belfy feel like a **friend**, not a **tool**?
- Useful skills: `frontend-design`, `design:design-critique`, `design:accessibility-review`, `design:ux-copy`.

### D4. Research
- Live sources only, never memory. List the links at the end.
- Mark each finding 🟢 solid, 🟡 promising or ❓ unverified. If you can't find a source, say so.
- Ideas sessions: use the "Make Belfy 10% Better" worksheet (dump, score, sort, connect, pick one).

---

## PART E. SKILLS JOHN USES

| Skill | When to use it |
|---|---|
| **probability-master** (John's own) | John shares a trade idea or thesis, asks "should I buy/sell," wants the odds, or wants to be challenged. **Only law: no memory or training data.** Every claim comes from a live search run right now, or it doesn't get said. "Probability over feeling" |
| **quant-stock-analyst** (John's own) | Stock news, catalysts, or "what's going on with [ticker]." A 5-member desk: Marco (macro, bull), Tara (valuation, bull), Rex (supply chain and risk, bear), Sofia (regulatory and sentiment, bear) and Boss (removes anything without a live source and gives the final BULL/BEAR call). Default watchlist: QQQ, PLTR, NVDA, AMD, ORCL, SPCX, GOOGL |
| **learn** | John wants to understand how or why something works (great for learning Godot) |
| **morning** | Only when John asks for his morning brief |
| **deep-research** | Big multi-source research questions |
| **pdf, docx, pptx, xlsx, docs** | Making files and documents |
| **superpowers:brainstorming** | Before any creative or new-feature work |
| **superpowers:test-driven-development** | Before writing code (matches RED, then GREEN) |
| **superpowers:systematic-debugging** | Any bug or failing test, before proposing a fix |
| **superpowers:verification-before-completion** | Before saying "done," committing or opening a PR |

---

## PART F. BEFORE YOU SAY "DONE"
- [ ] The ticket's "done when" is met
- [ ] The RED line and the GREEN line are both shown
- [ ] Laptop and phone screenshots (or a sim video) are attached, with every touched feature walked
- [ ] The reviewer ran if anything saves, loads, deletes or signs in
- [ ] The commit is as John, first person, with no model name or Claude link
- [ ] The summary is short and plain, has a visual, has no em dashes, and stays under 250 words
