# Is the desk fun? The proof, measured on the new page

## Read this first
These numbers are stand-ins. The real proof is the playtest sheet at the bottom, where my co-founder and I poke the page for 5 minutes and fill it in. A script can't tell us if it's fun.

I measured everything again on 24 Dec 2026. No number comes from an older report.

- **Laptop.** All 16 rows answer in 100 ms or less. The slowest is clip-seal-rock (50.9 ms).
- **Phone.** All 12 rows answer in 100 ms or less. The slowest is belfy (80.6 ms).
- **Slow machine, no graphics chip.** 1 of 16 rows is over 100 ms: clip-seal-harp-pup (102.2 ms). This one is only a worst case, so it can't fail the page.
- **Loops.** None flashes more than 3 times a second. The closest is wave (the big Belfy, awake (the first 2.5 seconds and 2.5 seconds after the mouse moves or a touch), then she rests) at 2.5.
- **Reduced motion.** The page holds still on both sizes.
- **Sound.** Off means off. It stays off after a reload.

## Latency, laptop (1440x900)
This is how long the page takes to show a change after I poke it. p50 is the middle run and max is the slowest one, 3 runs each. The limit is 100 ms. The cat and the clippings are in the notes window, so I opened that first.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | move the mouse onto her: she wakes up and blinks | 37.2 | 43.6 |
| time-machine | click the time machine: it hops | 21.2 | 22.4 |
| mountain | click the matterhorn: the flag shows | 28.8 | 30.1 |
| toy-folder | click the lab day folder: its photo opens | 19.4 | 23.8 |
| toy-pc | click the old computer: its screen blinks | 29.5 | 29.5 |
| toy-ball | click the ball: it hops | 18.3 | 21.1 |
| toy-floppy | click the floppy: it hops | 30.3 | 32.3 |
| toy-bin | click the bin: it tips over a little and wobbles | 24.4 | 31.6 |
| pixel-seal | click the pixel seal: it hops | 17.8 | 27.5 |
| gif | click the baby seal sticker: it hops | 20.6 | 26.9 |
| ring-alarm | click ring the alarm: the clock flashes pink | 29.3 | 31.1 |
| pixel-belfy | click the pixel Belfy in the desk card: she squishes | 48.9 | 49.1 |
| cat | click the pixel cat: it hops | 31.2 | 31.8 |
| clip-seal-harp-pup | press and pull the clipping sideways: it tilts | 47 | 49.7 |
| clip-seal-rock | press and pull the clipping sideways: it tilts | 47.4 | 50.9 |
| clip-seal-swim | press and pull the clipping sideways: it tilts | 42.8 | 44.4 |

## Latency, phone (375x812, dpr 2, touch)
Same test with taps, 3 runs each. The limit is the same. The folders and the clippings don't show on a phone, so they have no row.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | touch her: she wakes up and blinks | 79.9 | 80.6 |
| time-machine | tap the time machine: it hops | 60.1 | 60.5 |
| mountain | tap the matterhorn: the flag shows | 63.9 | 66.9 |
| toy-pc | tap the old computer: its screen blinks | 56.2 | 62.6 |
| toy-ball | tap the ball: it hops | 62.4 | 78 |
| toy-floppy | tap the floppy: it hops | 57.7 | 63.4 |
| toy-bin | tap the bin: it tips over a little and wobbles | 58.2 | 61.3 |
| pixel-seal | tap the pixel seal: it hops | 54.9 | 59.1 |
| gif | tap the baby seal sticker: it hops | 58.6 | 59.1 |
| ring-alarm | tap ring the alarm: the clock flashes pink | 57.7 | 60.8 |
| pixel-belfy | tap the pixel Belfy in the desk card: she squishes | 72.9 | 73.8 |
| cat | tap the pixel cat: it hops | 61.1 | 63.9 |

## Slow machine check, laptop with software graphics
The laptop test again in a browser that draws everything without a graphics chip, 1 to 2 runs each. Rows over 100 ms: clip-seal-harp-pup (102.2 ms).

| thing | p50 ms | max ms |
|---|---|---|
| belfy | 41.2 | 42.5 |
| time-machine | 29.9 | 30.8 |
| mountain | 26.9 | 28 |
| toy-folder | 41.5 | 51.3 |
| toy-pc | 23.4 | 29.2 |
| toy-ball | 29.1 | 29.1 |
| toy-floppy | 55.9 | 55.9 |
| toy-bin | 20.3 | 20.3 |
| pixel-seal | 20.2 | 20.2 |
| gif | 18.6 | 18.6 |
| ring-alarm | 63.1 | 63.1 |
| pixel-belfy | 58.3 | 58.3 |
| cat | 44.3 | 44.3 |
| clip-seal-harp-pup | 102.2 | 102.2 |
| clip-seal-rock | 59.8 | 59.8 |
| clip-seal-swim | 82.6 | 82.6 |

## Phone at dpr 3 (info only, needs a real phone)
Newer phones have even sharper screens. I tried 4 of the 12 phone rows that way, 4 runs each. All 4 rows answer in 100 ms or less. The slowest is belfy (80.8 ms). My test browser only pretends to be a phone, so this needs a real phone before it counts.

| thing | p50 ms | max ms |
|---|---|---|
| belfy | 77.3 | 80.8 |
| ring-alarm | 56.6 | 63.7 |
| pixel-belfy | 75.2 | 78.4 |
| cat | 63.1 | 65.2 |

## How I measured
- I used the real page on my own computer, never the live site.
- Nothing was sent. The test gave every sign-up call a fake answer.
- Browser: Chromium 141.0.7390.37. Graphics: NVIDIA GeForce RTX 5080, Direct3D 11.
- Other tests were running on the same computer, so the times can wobble a little.

## Idle loops
These are the moves that play over and over. Period is how long one loop takes. The limit is 3 flashes a second. The rows marked CSS are drawn by the page itself, and the rest are Rive animations. No photo sticker goes over the limit either. The alarm clock one is the closest, right at 3 on a laptop.

Two short moments do go over 3, in small patches: Belfy sliding in once when the page opens (4.5), and tapping the time machine as fast as I can (4). They are not loops, and with reduced motion on there are no moving drawings at all.

| loop | where | period s | flashes per s |
|---|---|---|---|
| wave | the big Belfy, awake (the first 2.5 seconds and 2.5 seconds after the mouse moves or a touch), then she rests | 1 | 2.5 |
| blink | the big Belfy, awake (the first 2.5 seconds and 2.5 seconds after the mouse moves or a touch), then she rests | 7 | 1.5 |
| carried | a clipping, held | 1.33 | 1 |
| blink | the pixel seals, awake, then they rest after 2.5 seconds without a touch | 6 | 0 |
| waves back | the ocean in sea.riv, not shown on the page now | 4.8 | 0.5 |
| waves front | the ocean in sea.riv, not shown on the page now | 3.2 | 1 |
| orbit | the time machine, always | 7 | 1 |
| float | the time machine, always | 5 | 0.5 |
| seconds | the time machine, always | 60 | 0 |
| breathe | the pixel Belfy in each room, always | 4.8 | 1 |
| blink | the pixel Belfy in each room, always | 5.5 | 2 |
| wave (CSS) | Belfy fin when Rive is off | 1 | 2.5 |
| blink (CSS) | Belfy eyes when Rive is off | 4 | 1 |
| blink (CSS) | the pixel seal when Rive is off | 6 | 1 |
| bob (CSS) | the big Belfy bubble, always, with Rive on too | 3.6 | 0.5 |
| bob (CSS) | the pixel Belfy picture when Rive is off | 4.8 | 0.5 |

## Reduced motion
Some people ask their device for less motion. I turned that on and counted how often the picture changed. The control rows have motion on, to show that the test can see movement.

| case | changed frames in 5 s |
|---|---|
| laptop reduced motion | 0 |
| phone reduced motion | 0 |
| laptop motion on (control) | 281 |
| phone motion on (control) | 269 |

## What you can play with
I counted each kind of thing once, even when the page has a few of them, like the folders, the seal GIFs and the pixel Belfys.

| thing | laptop | phone |
|---|---|---|
| toys | 6 | 5 |
| clippings | 3 | 0 |
| props | 1 | 1 |
| mountain | 1 | 1 |
| time machine | 1 | 1 |
| belfy | 1 | 1 |
| demos | 3 | 3 |
| total | 16 | 12 |

The toys are the folder, the old computer, the ball, the floppy, the bin and the pixel seal. The prop is the pixel cat. The demos are ring the alarm, the pixel Belfy and the seal GIFs.

## Sound on and off
I counted the sounds that started while I poked 8 things: the big Belfy, the time machine, the mountain, the start button, ring the alarm, a pixel Belfy, a photo sticker and the ball.

| case | sounds started |
|---|---|
| sound on | 28 |
| sound off | 0 |
| back on | 26 |

## Playtest sheet (5 minutes)
This is the real proof. Set a 5 minute timer, open the site, and just play. Don't read the page. Poke things. When the timer ends, fill in your own column. No wrong answers. Say if you used a laptop or a phone, and if the sound was on.

| question | John | co-founder |
|---|---|---|
| What did you poke first? | | |
| What did you keep doing, over and over? | | |
| What bugged you? | | |
| What felt like too much? | | |
| How fun was it, from 1 to 5? (1 is not fun, 5 is so fun) | | |
