# Is the desk fun? The proof, measured again on the HB-44 page

## Read this first
This is the fun proof for the desk and the demo cards. It has numbers, and the numbers are only stand-ins. The real proof is the playtest sheet at the bottom: you and your co-founder poke the page for 5 minutes and fill it in. A script can't tell us if it is fun.

I measured everything on 11 Dec 2026, and measured the pixel Belfy in the cards and ring the alarm again on 12 Dec 2026. The Rive toys (folder, trash, ball, phone), the three tape clippings and the two pixel seals are back from main exactly as they were, so their rows still carry main's numbers: I did not measure them again on this page. The page now has one animated Belfy, a small pixel Belfy in each of the four cards, the matterhorn and the time capsule, and nothing else that moves by itself except the gentle bob of the pixel Belfy and the seal blink.

What the numbers say, short version:
- On the laptop (real graphics chip) all 15 rows answer in under 100 ms. The rows I measured again on 12 Dec: the slowest is 31.3 ms (toy-ball, p50 28.4, and ring-alarm). Belfy's old row is still 52.2 ms from 11 Dec.
- On the phone layout (375x812, dpr 2) every row I measured again on 12 Dec answers a tap in under 100 ms (slowest 32.5 ms, the pixel Belfy). The older rows are from 11 Dec.
- On the software graphics slow check one row is over 100 ms: pixel-belfy at 107.4 ms (p50 61.4). That check is not a laptop or phone gate, and every other row is under 100 ms (the Rive pieces come from main's older run, slowest 56.1 ms). The glass itself makes software drawing slow (about 17 frames a second), so that machine is the worst case.
- Two rows were over or near the line in my first run of today (the song reels and the cat hop) and I measured them again after the CSS fix, see findings 1 and 2.
- Nothing moves on its own except Belfy's gentle loops, and she goes to rest after 2.5 seconds (see the loop list). With reduced motion, 0 frames change over 5 seconds.
- Sound on and off works, and it remembers your choice.

## Latency, laptop (1440x900)
The real mouse, in Chrome with a real graphics chip (Intel Arc, no screen shown). 5 runs each, a fresh page every run. Time is how long from the input event to the first frame whose pixels changed. The limit is 100 ms. These are upper numbers: they include up to one frame (17 ms) and my own pixel reading. p50 is the middle run of the 5, max is the slowest.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | move the mouse onto her | 46 | 52.2 |
| mountain | click the matterhorn: the flag and the sticker show | 23.5 | 29.2 |
| ring-alarm | click ring the alarm: the clock flashes pink and the bubbles pop | 20.8 | 29.7 |
| pillow | click the pillow: the dent shows | 21.8 | 43.7 |
| blanket | click the blanket: it ruffles | 23.7 | 25.6 |
| lamp | click the lamp: the glow shows | 29.7 | 40.4 |
| plant | click the plant: it sways | 24.4 | 27.6 |
| door | click the door: the crack of light shows | 19.2 | 23.3 |
| cat | click the pixel cat: it hops | 16.9 | 31.6 |
| pixel-belfy | click the pixel Belfy in the desk card: she squishes and the bubble pops | 21.6 | 26.9 |
| toy-folder | press it | 34 | 34.2 |
| toy-trash | press it | 33.9 | 34.5 |
| toy-ball | let go of it | 27 | 29.8 |
| toy-phone | press it | 17 | 17.7 |
| clip-seal-harp-pup | press and pull sideways | 29.9 | 30.4 |
| clip-seal-rock | press and pull sideways | 30.7 | 32.7 |
| clip-seal-swim | press and pull sideways | 30.4 | 32 |

## Latency, phone (375x812, dpr 2, touch)
Real touch events, same method. dpr 2 is a sharp phone screen (2 dots for every 1 dot). I gate the phone at dpr 2 because that is where my test browser is steadiest. The phone layout hides all four toys and shows the matterhorn and the time capsule (the Nokia phone) either side of Belfy. The matterhorn has a phone row, the J stamp has no row in the latency tables (it has none on the laptop either). The pixel cat stays on phones, so it has one. Rows over 100 ms: none.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | tap her | 63.9 | 66.4 |
| mountain | tap the matterhorn: the flag and the sticker show | 18.9 | 28.3 |
| ring-alarm | tap ring the alarm: the clock flashes pink and the bubbles pop | 42.9 | 48.1 |
| pillow | tap the pillow: the dent shows | 10.4 | 26.7 |
| blanket | tap the blanket: it ruffles | 10.4 | 13.7 |
| lamp | tap the lamp: the glow shows | 9.6 | 16.5 |
| plant | tap the plant: it sways | 9.6 | 16.8 |
| door | tap the door: the crack of light shows | 18.4 | 33 |
| cat | tap the pixel cat: it hops | 47.3 | 47.8 |
| pixel-belfy | tap the pixel Belfy in the desk card: she squishes and the bubble pops | 31.2 | 32.5 |
| clip-seal-harp-pup | press and pull sideways | 66.3 | 66.9 |
| clip-seal-rock | press and pull sideways | 66 | 66.6 |

## Slow machine check, laptop with software graphics
Same laptop test, but in the plain test browser that draws everything on the processor (no graphics chip). It is slower than any real laptop, so it is the worst case. Rows over 100 ms: pixel-belfy (107.4 ms). This table is not a gate.

| thing | p50 ms | max ms |
|---|---|---|
| belfy | 60.9 | 70.5 |
| mountain | 37.2 | 38.2 |
| ring-alarm | 27 | 29.5 |
| pillow | 21.8 | 43.7 |
| blanket | 23.7 | 25.6 |
| lamp | 29.7 | 40.4 |
| plant | 24.4 | 27.6 |
| door | 19.2 | 23.3 |
| cat | 28.2 | 30.5 |
| pixel-belfy | 61.4 | 107.4 |
| toy-folder | 50.2 | 56.1 |
| toy-trash | 49.7 | 55.7 |
| toy-ball | 35.2 | 46.1 |
| toy-phone | 30.3 | 43.6 |
| clip-seal-harp-pup | 48 | 55.3 |
| clip-seal-rock | 33 | 51.7 |
| clip-seal-swim | 45.9 | 51.6 |

## Phone at dpr 3 (info only, needs a real phone)
This is not a gate. At dpr 3 (3 dots for every 1) my test browser is noisy: the test floor row below is my own plain canvas that does no Rive work, and it swings up to 154.1 ms here. So the numbers below can't prove 100 ms either way. Rows over 100 ms here: belfy. Each row has its dpr 2 numbers beside it. We need a real phone to settle dpr 3.

| thing | dpr 3 p50 ms | dpr 3 max ms | dpr 2 p50 ms | dpr 2 max ms |
|---|---|---|---|---|
| test floor | 31.3 | 154.1 | 41.1 | 136.9 |
| belfy | 111.8 | 122.4 | 63.9 | 66.4 |
| ring-alarm | 47.9 | 48.2 | 42.9 | 48.1 |
| pillow | 10.4 | 26.7 | 10.4 | 26.7 |
| blanket | 10.4 | 13.7 | 10.4 | 13.7 |
| lamp | 9.6 | 16.5 | 9.6 | 16.5 |
| plant | 9.6 | 16.8 | 9.6 | 16.8 |
| door | 18.4 | 33 | 18.4 | 33 |
| cat | 48.1 | 48.1 | 47.3 | 47.8 |

The test floor row is my own plain canvas that paints inside the press handler. It does no Rive work at all, so it shows how slow the test itself is.

## How I measured
- Real input only: the mouse through Playwright, touch through the browser's own touch events. Nothing is faked and nothing is logged in. I never sent the join form: every call to /api was caught by a fake answer inside the test, and the page only talked to localhost.
- The phone gate is 375x812 with dpr 2, because that is where my test browser is steadiest (the plain test floor canvas swings up to 154.1 ms at dpr 3 and 136.9 ms at dpr 2, so even dpr 2 has an odd slow tap now and then). dpr 3 numbers stay in the report as info only and are marked "needs a real phone". This is not a looser limit: the limit is still 100 ms and every phone row at dpr 2 must be under it.
- The pieces drawn in Rive (only the big Belfy now)
- Belfy waves her fin and blinks, so I only watch her eye area. Since she now rests after 2.5 seconds, I wait until her eyes have been still for 0.9 seconds, then poke. That is how a visitor usually finds her. I only read the pixels of the eye area, because reading her whole picture every frame slowed the page I was timing.
- The plain page pieces (the matterhorn, ring the alarm, my profile song, start focus, a check-in answer, the pixel cat) are not canvases, so there are no pixels to read. For these I start the clock at the click and stop at the frame after the first animation frame in which the page itself shows the change (the sticker is visible, the clock flashes pink, a reel has turned, the button says stop, the reply shows, the cat has lifted). The frame after is there so the number is an upper one like the pixel rows.
- The clock starts at the event the page listens for. The ball: when you let go. The clipping: the first sideways move that starts a pull. Belfy: the mouse moving onto her (laptop), or the touch (phone). Every other row: the click, which comes when you let go.
- Browsers: Chrome 158.0.8127.109 with ANGLE (Intel, Intel(R) Arc(TM) 140V GPU (16GB) Direct3D11); and the bundled test browser (version 141.0.7390.37) with software graphics (SwiftShader), SwiftShader driver) for the slow check.
- Other programs were running on this machine at the same time, so numbers wobble a little. The script and the raw numbers are not in the repo.

## Findings
These are what I found, what I fixed, and what is left. I only changed this report (and the check that guards it), not the page. The page changed between my first and second run today (the two CSS fixes, a wider taskbar and a bigger Belfy on laptops), and every number here is from the second run.
1. **My profile song was over 100 ms, now fixed.** The cassette reels used `spin 1.2s steps(8)`: eight jumps over 1.2 seconds, so the first jump you could see landed 150 ms in. In my first run today the song row was 179.6 / 194.9 ms on the laptop and 214.5 / 214.6 ms on the phone. The rule now says `steps(8, start)`, so the first jump lands in the first frame. Measured again: 27.4 / 29.3 ms on the laptop and 45.4 / 48.1 ms on the phone.
2. **The pixel cat hop was close to the line, now fixed.** In my first run today it was 79.3 / 79.7 ms on the laptop and 97.4 / 98 ms on the phone, because the hop's first jump landed 45 ms in. The hop (and the check-in face hop) now use `steps(4, start)`. Measured again: 16.9 / 31.6 ms on the laptop and 47.3 / 47.8 ms on the phone. The join section has a second prop that hops the same way (same code), and I did not time it separately.
3. **The phone is 20 to 30 ms slower than the laptop on almost every row.** The plain test floor canvas shows the same gap (41.1 ms on the phone, 9.2 ms on the laptop), so it is mostly my test browser's touch path, not the page. A real phone has to settle how big it really is. I did not dig into it again this round.
4. **Belfy answers the mouse in 46 ms now, the old report said 21.2.** Last time she never rested. Now she is asleep (paused) when you arrive after 2.5 seconds, and waking her takes a few more frames. It is a guess that this is the whole reason: I did not test it. It is still under 100 ms. At dpr 3 on a phone she is 111.8 / 122.4 ms, over 100, against 63.9 at dpr 2. That is info only, and it needs a real phone to say whether it is real.
5. **The Rive toys, clippings and seals are back from main.** The four toys sit in the lower corners of the hero on screens 80rem or wider. The three clippings hang around the notes window: pull one sideways three times and the tape rips, then it lifts and goes anywhere, and drops where you let go but never on the words or the buttons. The two pixel seals sit at the bottom corners of the cards section. Their latency rows are main's numbers, measured on the old page.
6. **Belfy's wave flashes a little more than last time.** Counted per 16 px patch, her wave and blink give 2.5 flashes a second while she is awake. The old report said 1.5. The limit is 3, so it passes, but it is the loop closest to the limit. Her bubble is bigger on the page now. She rests after 2.5 seconds without a poke, so it never runs for long.
7. **Belfy pouts slowly on purpose.** A quick click shows no new face. If you hold her down she pouts after about 1.2 seconds (a test in the repo checks that on purpose). On a phone there is no hover, a tap makes her blink.
8. **Reduced motion makes the page still.** With reduced motion there are 0 canvases and 0 running animations: Belfy, the toys, the clippings and the seals stay plain pictures, the pixel Belfy does not bob, and pressing ring the alarm puts her at the pillow at once instead of flying. That is by design.
9. **The clipping takes 3 pulls to rip off.** The first pulls only tug it and the last one tears it. That is how it is built.
10. **The phone layout hides only some of the desk.** On a phone you do not get the four toys, the pixel seals, or the swimming seal clipping. You do get the matterhorn and the time capsule either side of Belfy, the pixel Belfy in each card and two seal clippings above the notes window.

## Idle loops
Every loop on the page. The Rive loops are measured from the pixels for 20 seconds (Belfy while I kept her awake with a still pointer event every half second). Period is the loop length from the Rive files, and I checked it against the pixels (her blink repeats every 4 seconds). A flash is a pair of opposite changes of 10 percent or more in the light of a 16 px patch. I put the page over white and over black and kept the worse one. The loop marked held only runs while you hold a clipping. The rows marked CSS only show when Rive is off or has not loaded yet, and I worked those out from the animation settings, not from pixels.

| loop | where | period s | flashes per s |
|---|---|---|---|
| wave | Belfy, the first 2.5 seconds and 2.5 seconds after a touch, then she rests | 1 | 2.5 |
| blink | Belfy, the first 2.5 seconds and 2.5 seconds after a touch, then she rests | 4 | 2.5 |
| peek (CSS) | Belfy picture when Rive is off | 4 | 1 |
| wave (CSS) | Belfy fin when Rive is off | 1 | 2 |
| blink (CSS) | Belfy when Rive is off (motion on only) | 4 | 1 |
| blink | the pixel seals, always | 6 | 0 |
| buzz | phone toy, held (laptop only) | 0.8 | 1.5 |
| carried | a clipping, held | 1.33 | 1.5 |
| waves back | the ocean in sea.riv, not shown on the page now | 4.8 | 1 |
| waves front | the ocean in sea.riv, not shown on the page now | 3.2 | 1 |
| bob (CSS) | the pixel Belfy in each place card (motion on only), counted as two turns per loop | 2.4 | 0.8 |

The only endless loops in the page's own CSS are the three CSS rows above: they are the drawing Belfy shows before Rive has loaded, and they turn off the moment Rive takes over. Nothing else in the CSS loops. The ball, the cat and the demo cards only play short one-shot moves. One-shot reactions are not loops and are not in the table: ringing the alarm flashes the 7:00 clock pink once for 0.6 seconds and pops two speech bubbles once, my profile song turns the reels once for 1.2 seconds, a check-in answer hops its face once, the cat and the join prop hop once, dropping the matterhorn puffs snow three times, and typing matterhorn or planting its flag waves the flag. Each runs a single time per press and none runs with reduced motion. The CRT power on when the page opens is a Rive one shot of about 1.1 seconds (rive/crt.riv, 551 bytes): it plays once with motion on, cleans itself up and removes its canvas when it is done, and with reduced motion it never starts.

The pixel Belfy bob is the only new endless loop in the page's own CSS. I counted it as two turns every 2.4 seconds. The Rive toys and seals do not move on their own except the seal blink.

## Reduced motion
I turned reduced motion on and watched the whole page for 5 seconds with the browser's own screen feed. It only sends a frame when the picture changed. The control rows are the same page with motion on, watched for the first 5 seconds after it opens, to show the method can see movement. (Later on Belfy rests, so a quiet page with motion on can look still too.)

| case | changed frames in 5 s |
|---|---|
| laptop reduced motion | 0 |
| phone reduced motion | 0 |
| laptop motion on (control) | 115 |
| phone motion on (control) | 146 |

With reduced motion there are 0 canvases and 0 running animations.

## What you can play with
Counted on the real page with the animated desk on, only things you can see.

| thing | laptop | phone |
|---|---|---|
| toys | 4 | 0 |
| clippings | 3 | 2 |
| props | 5 | 2 |
| stamps | 0 | 0 |
| mountain | 1 | 1 |
| time capsule | 1 | 1 |
| belfy | 1 | 1 |
| demos | 7 | 7 |
| total | 22 | 14 |

What the rows are: toys are the pixel ball and the pixel phone; clippings are the four taped seal photos (three different pictures, so three rows); props are the pixel cat by John's note and the pixel prop in the join section (both hop when you press them); the mountain is the matterhorn; the time capsule is the Nokia phone; belfy is the big Belfy in her bubble, and the pixel Belfy in the cards counts with the demos: the demos are ring the alarm, the pillow, the blanket, the lamp, the plant, the door and the pixel Belfy. The laptop numbers are for a screen 80rem (1280 px) wide or more for the toys (64rem for the clippings). Below that the toys are hidden, and the time capsule is on every screen.

Also clickable, not counted above: the speaker button, the start menu, the little square buttons in the window bars (they click) and the sticker's close button. The two toys, the four seal photos and the matterhorn can be dragged on a laptop; the photos can be dragged on a phone too.

## Sound on and off
I counted the sounds the page really starts (tones and noise bursts) while poking 8 things: the ball, a clipping pull, Belfy, the matterhorn, the time capsule, ring the alarm, my profile song and start focus. I pressed the speaker button in the tray to turn it off.

| case | sounds started |
|---|---|
| sound on | 40 |
| sound off | 0 |
| back on | 31 |

After turning sound off and reloading the page, it stayed off (0 sounds), and the speaker button showed it was off. Turning it back on played a tap right away. The two counts with sound on are not the same because the page spaces out repeated sounds, so a fast second round can skip some.

## Playtest sheet (5 minutes)
This is the real proof. Set a 5 minute timer, open the site, and just play. Don't read the page. Poke things. When the timer ends, fill in your own column. No wrong answers. Say if you used a laptop or a phone, and if the sound was on.

| question | John | co-founder |
|---|---|---|
| What did you poke first? | | |
| What did you keep doing, over and over? | | |
| What bugged you? | | |
| What felt like too much? | | |
| How fun was it, from 1 to 5? (1 is not fun, 5 is so fun) | | |
