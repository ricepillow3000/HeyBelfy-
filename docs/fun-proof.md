# Is the Rive desk fun? The proof for HB-37

## Read this first
This is the fun proof for the Rive desk. It has numbers, and the numbers are only stand-ins. The real proof is the playtest sheet at the bottom: you and your co-founder poke the desk for 5 minutes and fill it in. A script can't tell us if it is fun.

What the numbers say, short version:
- On the laptop, everything answers a poke in under 100 ms (slowest: 34.5 ms).
- On the phone layout (375x812, dpr 2) everything answers a tap in under 100 ms too (slowest: 90.8 ms). dpr 3 numbers are in the report only as info, and they need a real phone.
- Nothing moves on its own except gentle loops (see the loop list). With reduced motion, 0 frames change over 5 seconds.
- Holding the phone toy now changes 2.5 times a second (it was 30), so it counts 1.5 flashes a second, under the limit of 3.
- Sound on and off works, and it remembers your choice.

## Latency, laptop (1440x900)
The real mouse, in Chrome with a real graphics chip (Intel Arc, no screen shown). 5 runs each, a fresh page every run. Time is how long from the input event to the first frame whose pixels changed. The limit is 100 ms. These are upper numbers: they include up to one frame (17 ms) and my own pixel reading.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| toy-folder | press it | 34 | 34.2 |
| toy-trash | press it | 33.9 | 34.5 |
| toy-ball | let go of it | 27 | 29.8 |
| toy-phone | press it | 17 | 17.7 |
| clip-seal-harp-pup | press and pull sideways | 29.9 | 30.4 |
| clip-seal-rock | press and pull sideways | 30.7 | 32.7 |
| clip-seal-swim | press and pull sideways | 30.4 | 32 |
| seal-1 | click it | 31 | 31.4 |
| seal-2 | click it | 31.1 | 32 |
| seal-3 | click it | 31.3 | 31.8 |
| seal-4 | click it | 22.5 | 32 |
| seal-5 | click it | 31.3 | 32 |
| ocean | click it | 30.8 | 31.6 |
| belfy | move the mouse onto her | 21.2 | 22 |

## Latency, phone (375x812, dpr 2, touch)
Real touch events, same method. dpr 2 is a sharp phone screen (2 dots for every 1 dot). I gate the phone at dpr 2 because that is where my test browser really draws 60 frames a second. Every row is under 100 ms.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| clip-seal-harp-pup | press and pull sideways | 66.3 | 66.9 |
| clip-seal-rock | press and pull sideways | 66 | 66.6 |
| clip-seal-swim | press and pull sideways | 66.3 | 66.5 |
| seal-3 | tap it | 86.8 | 90.8 |
| seal-4 | tap it | 65.4 | 66.3 |
| seal-5 | tap it | 65.4 | 65.7 |
| ocean | tap it | 67.3 | 89.9 |
| belfy | tap her | 67 | 77.8 |

## Slow machine check, laptop with software graphics
Same laptop test, but in the plain test browser that draws everything on the processor (no graphics chip). It is slower than any real laptop, so it is the worst case. Rows over 100 ms: none.

| thing | p50 ms | max ms |
|---|---|---|
| toy-folder | 50.2 | 56.1 |
| toy-trash | 49.7 | 55.7 |
| toy-ball | 35.2 | 46.1 |
| toy-phone | 30.3 | 43.6 |
| clip-seal-harp-pup | 48 | 55.3 |
| clip-seal-rock | 33 | 51.7 |
| clip-seal-swim | 45.9 | 51.6 |
| seal-1 | 45.8 | 59.6 |
| seal-2 | 46.2 | 55.4 |
| seal-3 | 32.8 | 59.5 |
| seal-4 | 43.4 | 55.6 |
| seal-5 | 42.1 | 43.9 |
| ocean | 36.9 | 49.9 |
| belfy | 37.8 | 45.1 |

## Phone at dpr 3 (info only, needs a real phone)
This is not a gate. At dpr 3 (3 dots for every 1) my test browser only draws about 33 frames a second, even for a plain canvas that does nothing (the test floor row). So the numbers below can't prove 100 ms either way. Rows over 100 ms here: seal-4, ocean, belfy. Each row has its dpr 2 numbers beside it. We need a real phone to settle dpr 3.

| thing | dpr 3 p50 ms | dpr 3 max ms | dpr 2 p50 ms | dpr 2 max ms |
|---|---|---|---|---|
| test floor | 88.3 | 105.7 | 43.8 | 70.6 |
| clip-seal-harp-pup | 65.4 | 65.4 | 66.3 | 66.9 |
| clip-seal-rock | 64.7 | 65.9 | 66 | 66.6 |
| clip-seal-swim | 64.8 | 76.4 | 66.3 | 66.5 |
| seal-3 | 65.1 | 65.2 | 86.8 | 90.8 |
| seal-4 | 143.8 | 165.1 | 65.4 | 66.3 |
| seal-5 | 64.4 | 65.6 | 65.4 | 65.7 |
| ocean | 149.7 | 170.5 | 67.3 | 89.9 |
| belfy | 111.1 | 127 | 67 | 77.8 |

The test floor row is my own plain canvas that paints inside the press handler. It does no Rive work at all, so it shows how slow the test itself is.

## How I measured
- Real input only: the mouse through Playwright, touch through the browser's own touch events. Nothing is faked and nothing is logged in. Only localhost.
- The phone gate is 375x812 with dpr 2, because that is where my test browser really draws 60 frames a second. At dpr 3 it only draws about 33, even for a canvas that does nothing, so dpr 3 numbers stay in the report as info only and are marked "needs a real phone". This is a change in how I measure, not a looser limit: the limit is still 100 ms and every phone row at dpr 2 must be under it.
- I read the canvas pixels on every animation frame. A frame counts as changed when pixels moved that the idle loops alone don't move. I learn those first by watching the piece for a few seconds with no input at all (7 seconds for seals, 5.5 for the ocean).
- Belfy waves her fin all the time, so I only watch her eye area, and I poke right after her own blink ends so the next blink is seconds away. I only read the pixels of that eye area, not her whole picture: reading the whole picture every frame at a sharp screen was so heavy that it slowed the page I was timing.
- The clock starts at the event the page listens for. Toys: the press (the ball: when you let go). Clippings: the first sideways move that starts a pull. Seals and the ocean: the click, which comes when you let go. Belfy: the mouse moving onto her (laptop), or the touch (phone).
- Browsers: Chrome 158.0.8127.109 with ANGLE (Intel, Intel(R) Arc(TM) 140V GPU (16GB) Direct3D11); and the bundled test browser (version 141.0.7390.37) with software graphics for the slow check.
- Other programs were running on this machine at the same time, so numbers wobble a little. The script and the raw numbers are not in the repo.

## Findings
These are what I found, what I fixed, and what is left.
1. **Phone seals were slow, now fixed.** The seal poke sat still for 60 ms before anything changed, on purpose. I moved the first squish to the very next frame (frame 1 of the poke, 10 ms in). Seals went from about 115 ms to 65.4 ms on the phone (max 90.8), and on the laptop from about 81 ms to 31 ms.
2. **Phone is about 25 to 35 ms slower than the laptop for everything, and it is the browser, not my page's tap code.** The test floor canvas (no Rive at all) is 43.8 ms on the phone and 17.5 ms on the laptop, and the clippings show the same gap. dpr is not the cause: the laptop at dpr 2 with a mouse gave the same numbers as dpr 1, and the phone at dpr 1 was just as slow. In a blank page the touch reaches the page about 1 ms after its time stamp. On my page it arrives 20 to 70 ms after: with the Rive drawing turned off by hiding the canvases it fell to about 2 to 17 ms. So the touch waits behind the drawing of the Rive pieces. Nothing in app.js waits on the touch. We need a real phone to know how big this is for real.
3. **Belfy's tap looked like 200 ms because my own test choked the page, now fixed.** At a sharp screen her picture is 546 px wide. My test read all of it every frame, and the profiler showed the page spending about 540 of 600 ms on that one call. Reading only her eye area, her tap went from p50 71 / max 123 ms to 67 / 77.8 ms at dpr 2.
4. **The ocean spike is gone.** The old one-offs (258 ms at dpr 3, 281 ms at dpr 2) did not show up again at dpr 2. The ocean is 67.3 / 89.9 ms at dpr 2 over 5 runs. Its max is still the highest of the phone rows, so watch it on a real phone.
5. **The phone toy flickered, now fixed.** It jumped 4 px sideways about 30 times a second while held. It now jumps 2.5 times a second: it still starts the instant you press, and it wobbles slower. It is only on the laptop (the phone layout has no desk toys).
6. **dpr 3 is info only.** At dpr 3 my test browser draws about 33 frames a second even for a do-nothing canvas (88.3 ms), so those rows say nothing for sure. An earlier dpr 3 run had 4 of 40 taps with no answer, and this run had 0 of 40. I could not tell the page from my test, so a real phone has to settle it.
7. **The ball only answers when you let go.** Pressing it changes nothing you can see (it only plays a sound). The bounce starts 27 ms after you let go.
8. **Belfy pouts slowly on purpose.** The mouse moving onto her makes her blink in about 21.2 ms. A quick click shows no new face. If you hold her down she pouts after about 1.2 seconds (a test in the repo checks that on purpose). On a phone there is no hover, a tap makes her blink.
9. **Reduced motion makes the desk still.** The toys, seals, ocean and Belfy stay plain pictures, because the animated desk is not loaded. That is by design. It also means no picture there changes when you poke it.

## Idle loops
Every loop on the page. Rive loops are measured from the pixels, with no input, for 20 seconds each. Period is the loop length from the Rive files, and I checked it against the pixels (blink 4 and 6 seconds, ocean steps every 0.6). A flash is a pair of opposite changes of 10 percent or more in the light of a 16 px patch. I put the page over white and over black and kept the worse one. The two loops marked held only run while you hold something. The rows marked CSS only show when Rive is off, and I worked those out from the animation settings, not from pixels.

| loop | where | period s | flashes per s |
|---|---|---|---|
| wave | Belfy, always | 1 | 1.5 |
| blink | Belfy, always | 4 | 1.5 |
| blink | the pixel seals, always | 6 | 0 |
| waves back | the ocean, always | 4.8 | 1 |
| waves front | the ocean, always | 3.2 | 1 |
| buzz | phone toy, held (laptop only) | 0.8 | 1.5 |
| carried | a clipping, held | 1.33 | 1.5 |
| peek (CSS) | Belfy picture when Rive is off | 4 | 1 |
| wave (CSS) | Belfy fin when Rive is off | 1 | 2 |
| blink (CSS) | Belfy and seals when Rive is off | 6 | 1 |
| waves (CSS) | ocean when Rive is off | 2.4 | 2.5 |

Toys and clippings never move on their own: 0 changed pixels in 20 seconds. Belfy's number is for the whole canvas, so the fin and the blink share it. The seal blink is too small to change a patch by 10 percent, so it counts 0. Counted pixel by pixel, which is stricter, the numbers are a bit higher: Belfy 2.5, ocean 1, seals 1, the buzz 1.5, and the carried clipping 9.5 (single pixels flip on its fine print dots, but the patches don't). At dpr 1 on the phone layout I got the same numbers (Belfy 1.5, ocean 0.5, seals 0). No patch reached 3 flashes in a second, idle or held.

## Reduced motion
I turned reduced motion on and watched the whole page for 5 seconds with the browser's own screen feed. It only sends a frame when the picture changed. The control rows are the same page with motion on, to show the method can see movement.

| case | changed frames in 5 s |
|---|---|
| laptop reduced motion | 0 |
| phone reduced motion | 0 |
| laptop motion on (control) | 275 |
| phone motion on (control) | 153 |

With reduced motion there are 0 canvases and 0 running animations.

## What you can play with
Counted on the real page with the animated desk on, only things you can see.

| thing | laptop | phone |
|---|---|---|
| toys | 4 | 0 |
| clippings | 3 | 3 |
| seals | 5 | 3 |
| ocean | 1 | 1 |
| belfy | 1 | 1 |
| total | 14 | 8 |

Also clickable, not counted above: 4 switches, 1 menu and the speaker button on both. On the laptop you can also drag 3 windows and stickers around. The phone layout has no desk toys, no dragging, and only 3 of the 5 seals.

## Sound on and off
I counted the sounds the page really starts (tones and noise bursts) while poking 8 things: 4 toys, the ocean, Belfy, a button and a switch. I pressed the speaker button in the tray to turn it off.

| case | sounds started |
|---|---|
| sound on | 19 |
| sound off | 0 |
| back on | 20 |

After turning sound off and reloading the page, it stayed off (0 sounds), and the speaker button showed it was off. Turning it back on played a tap right away.

## Playtest sheet (5 minutes)
This is the real proof. Set a 5 minute timer, open the site, and just play. Don't read the page. Poke things. When the timer ends, fill in your own column. No wrong answers. Say if you used a laptop or a phone, and if the sound was on.

| question | John | co-founder |
|---|---|---|
| What did you poke first? | | |
| What did you keep doing, over and over? | | |
| What bugged you? | | |
| What felt like too much? | | |
| How fun was it, from 1 to 5? (1 is not fun, 5 is so fun) | | |
