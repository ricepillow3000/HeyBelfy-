# Waitlist redesign: heyclicky layout, scroll motion, the shirt, the kelp game

Date: 2026-12-10. Owner: John. Status: approved by John in chat on 2026-12-10 ("Approve it").

Colours: only the existing Belfy palette (sea #6086F2, mist #9FABCF, navy #25335C, ink #141C33, pink #FF9DB8, white) and mixes of them. John picked this on 2026-12-10.

## Why

The page is one long column of windows, so it feels repetitive and the sides look empty. John wants it to feel planned and professional while staying retro: laid out like heyclicky.com, with a gentle intro, things that appear bit by bit as you scroll, and old Windows looking tabs and windows. Two new things to play with: a shirt visitors sign (with a sticky note idea for Belfy) and a seal game.

## Goals

- Sections laid out in different shapes (zigzag, grid, side by side), not one column.
- Scroll motion like heyclicky: sections fade, rise and grow as they enter, and replay when you scroll back; in the features part the row nearest the middle of the screen is bright and the rest dim, following the scroll.
- Keep the intro that is already there (HB-29: pieces fade up 16 ms apart, done under 1 s).
- Win98 look everywhere: windows, title bars with 3 buttons, tabs, the taskbar, pixel seals.
- shirt.app: signing the shirt is joining the waitlist; everyone sees signatures and notes right away.
- ocean.gif grows into a big window with a play button: a tap-to-swim game where Belfy swims through gaps between kelp.

## Non-goals

- No sign in, no accounts, no admin page.
- No new animation library (no GSAP, no Lenis, no Framer).
- No copying heyclicky's art, colours, text or code: only the layout ideas and motion approach (John's rule: copy the technique, never other sites' colours or assets).
- Nothing about Flappy Bird's look, name, pipes, bird or sounds. Our own seal, kelp and ocean.

## Anti-goals (a failure even if it works)

- The join button is ever hard to find or blocked by the game or motion.
- Motion that makes people sick or slow: everything stops with reduced motion, taps answer under 100 ms (docs/fun-proof.md).
- A visitor's email ever shows on the page.
- Rude notes sitting on the shirt with no way to take them down.

## What heyclicky does (researched 2026-12-10)

- Intro: no splash. Title fades up first (.05 s), then about 20 pieces, 16 ms apart, opacity 0 to 1 and 8px rise over .45 s ease-out, all settled by about 1 s.
- Reveal on scroll: IntersectionObserver adds a class when a section enters (rootMargin bottom -2%), removes it when fully out, so it replays. Hidden state: opacity 0, 22px lower, scale .965; shown: opacity over .55 s, move and scale over .7 s, cubic-bezier(.2,.7,.25,1). Extra delays .12 s and .24 s for later pieces.
- Focus row: in the features zigzag, the row nearest the screen middle is full; others opacity .3 and scale .8 (phone .15 and .75).
- Layout: full-bleed sections, features zigzag (window one side, words the other, swapping each row), 3 cards side by side, a narrower FAQ column.
- Reduced motion: no reveals, no dimming, everything shown at once.

## Approaches considered

1. Browser-native scroll timelines (CSS animation-timeline: view()) for everything. Smooth, no JS, but reveals would not "play" like heyclicky's; they scrub only.
2. IntersectionObserver reveals only (heyclicky's way). Works everywhere, but the focus row would not follow the scroll.
3. GSAP ScrollTrigger. Most power, but a big pinned dependency and it needs a frame loop in page code.

**Picked (John, 2026-12-10): 1 + 2 together**, the same split heyclicky uses. Reveals use IntersectionObserver plus CSS transitions. The focus row uses CSS animation-timeline: view(); browsers without it show every row at full strength. No library.

## Decisions John made

- Layout: heyclicky style sections, not one column; fill the sides.
- Intro: gentle, bit by bit (already built in HB-29, kept).
- Scroll: pops up based on scroll position; approaches 1 + 2.
- Buttons and chrome: old Windows tabs and windows.
- Shirt: everyone sees notes right away; signing = joining the waitlist.
- Hero: Belfy swims behind the title and buttons; watch only (John picked option 1).
- Game: lives in ocean.gif. Click it, it grows big but not full screen, press play, tap to swim through kelp gaps.
- The page's ban on animation loops stays, except one game file may run a frame loop.
- Shadows: none on windows, toys or clippings (HB-43, merged).

## The page, top to bottom

```
taskbar (fixed, bottom)          start | notes | settings | shirt | join        7:00 AM
1 hero        title, line, 2 buttons; Belfy swims slowly behind; desk icons left;
              ocean.gif + belfy-peek windows right (as now)
2 what she does   zigzag of 4 rows: readme.txt, settings.app, alarm.app, build-log.txt
              each row = the window one side, its words the other, sides swap;
              focus row bright, others dim
3 sign + join shirt.app (left, wide)  |  join.app (right): one form signs and joins
4 from us     notes-from-john.txt (letter) beside notes.txt (small nudges)
footer
```

- Content width up to about 1240px, sections full bleed, side gutters as now.
- Phone (under 600px): every row stacks: words, then the window. Zigzag becomes one column; the focus dim uses phone values.
- Tabs: section windows can carry Win98 tabs where a window has more than one view (alarm.app: "how it works" / "sounds"; shirt.app: "shirt" / "notes"). Builder may add tabs only where they hold real content.
- The existing pieces keep working: clippings rip and retape anywhere, desk toys, seals, sounds, Belfy's moods.

## Motion rules

- Intro: unchanged (HB-29).
- Reveal: every section window and its words use the heyclicky numbers above. Replays when the section fully leaves and comes back.
- Focus row: section 2 only, CSS view timeline, row opacity .3 to 1 to .3 and scale .8 to 1 to .8 across its pass through the screen.
- Hero swim: Belfy drifts on a slow loop behind the title (Rive, like the other animations), never over the buttons, paused when the hero is off screen.
- Reduced motion: no reveal, no dim, no hero swim; everything shown. The game still plays (it is user started).
- No timers or animation loops in page code. The only exception is the game file (below).

## shirt.app

What a visitor sees: a big white pixel tee in a window. Signatures are names written in a handwriting font, scattered at slight angles across the shirt. Click or tap a name: a pale pink sticky note (pink mixed with white, darker pink strip on top) opens next to it with that person's idea for Belfy. Esc or click away closes it.

Signing: the join form gets two new optional fields, "name for the shirt" (up to 24 characters) and "your idea for Belfy" (up to 140 characters). Email stays required. Leave the name empty and you join without signing. After a good submit the new name appears on the shirt at once.

Storage (Cloudflare worker, same WAITLIST KV):
- The email record gains name and note. One signature per email: a second submit with the same email does not add a second name.
- A separate list of public signatures holds only name, note, date and a random id. Never the email.
- GET /api/shirt returns the newest public signatures (up to 200), cached a short while.
- Bad-word filter on name and note before saving; a blocked word gets a friendly "please keep it kind" message.
- Taking one down: John hides a signature by its id with one wrangler command (written in the README). No admin page.
- The privacy line under the form changes to say the name and idea are public and the email is not.

## ocean.gif game

- Closed: the ocean window as now, with a small "play" tab on its title bar.
- Click: the window grows to about 80% of the screen (phone: nearly full), centered, the page dimmed but visible around it. Close with x or Esc.
- Start screen: Belfy bobbing, "press play". Play: tap, click or space makes Belfy swim up; she sinks slowly. Kelp stalks grow from the bottom and hang from the top with a gap between; they scroll left. Each gap passed is +1. Touching kelp or the sea floor ends the run: "game over", score, best score, "play again".
- Art: pixel art in the site's palette only (John, 2026-12-10: "palette"): water sea blue #6086F2, kelp navy #25335C with a mist #9FABCF edge, navy sea floor, Belfy white with pink cheeks. No new colours; the palette check stays as is.
- Sound: uses the existing sound switch (swim bloop, point ding, bump).
- Best score saved on the device. No leaderboard.
- Code: its own file (site/game.js) with a requestAnimationFrame loop that only runs while the window is open and playing. The page-wide no-loop check changes to allow that one file.
- Keyboard and screen reader: the window is a dialog with a label; space or enter to swim; focus returns to ocean.gif on close.

## Build order (one ticket and PR each)

1. Layout and scroll motion (sections 1 to 4, reveals, focus row, tabs). Biggest change; everything else sits in it.
2. ocean.gif game.
3. shirt.app with the worker change (saves and loads, so a fresh security reviewer).

## Checks each part must pass

- Every part: RED then GREEN, site and python suites, laptop 1440x900 and phone 375x812 screenshots, reduced motion screenshots, taps under 100 ms (fun-proof timings).
- Layout: no section is a single full-width column on laptop except the hero; nothing overflows 360px.
- Game: score goes up only when passing a gap; loop stops when closed (no frames drawn while closed).
- Shirt: email never in GET /api/shirt; second sign with same email adds nothing; filter blocks a planted bad word; hidden id disappears.

## Calls made after the builder check (Orchestrator's calls, John can change any)

- "Right away" means: the signer sees their name on the shirt the moment they submit; everyone else sees it on their next page load (within about a minute). No live updates, so no timers in page code.
- Storage: one KV key per signature (`sig:<time>:<random id>`), read with a prefix list. No single shared list, so two people signing at once never lose each other. Hiding = deleting that one key with wrangler.
- Old signups: someone already on the list with no name can sign once. Every submit gets the same success reply whether or not it was saved, so the reply never reveals that an email is on the list; the name shows on the signer's own screen only.
- Flood protection: the worker allows at most 5 signs an hour from one IP (a KV key with a 1 hour expiry), plus the existing hidden honeypot field. No Turnstile (no third-party script).
- Zigzag rows reuse the windows the site already has, instead of new art: readme.txt, settings.app (switches), alarm.app (clock and steps), build-log.txt, each beside its words. Section 3 (desk grid) is dropped; notes.txt joins section 5.
- Hero swim: a new small swimming Belfy artboard in rive/belfy, shared art with the game's sprite, shown on phones too. belfy-peek stays.
- The game opens from the "play" tab on ocean.gif's title bar or a click on its picture; dragging still uses the rest of the title bar.

## Left to the builder

Exact copy text for the new zigzag rows (from the current settings and readme text), kelp spacing and game speed (tune for fun: a first-timer should pass about 3 gaps), handwriting font choice (a Google Font with a free licence), the bad-word list source.
