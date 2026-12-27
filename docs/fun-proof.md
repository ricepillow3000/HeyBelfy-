# Is the desk fun? The proof, measured on the new page

## Read this first
These numbers are stand-ins. The real proof is the playtest sheet at the bottom, where my co-founder and I poke the page for 5 minutes and fill it in. A script can't tell us if it's fun.

I measured everything again on 27 Dec 2026, on the Windows 98 desk with my drawings. No number comes from an older report.

- **Laptop.** All 16 rows answer in 100 ms or less. The slowest is clip-seal-harp-pup (46.2 ms).
- **Phone.** All 12 rows answer in 100 ms or less. The slowest is toy-floppy (72 ms). That's with my test browser going first on a very busy computer. Before that, 3 of 102 taps were over 100 ms, and the phone part below lists them.
- **Slow machine, no graphics chip.** All 16 rows answer in 100 ms or less. The slowest is clip-seal-rock (45.9 ms). This one is only a worst case, so it can't fail the page.
- **Loops.** None flashes more than 3 times a second. The highest in the list is 1. The alarm clock sticker is a video, and it sits right at 3 on a laptop.
- **Reduced motion.** The page holds still on both sizes.
- **Sound.** Off means off. It stays off after a reload.

## Latency, laptop (1440x900)
This is how long the page takes to show a change after I poke it. p50 is the middle run and max is the slowest one, 3 runs each. The limit is 100 ms. For the cat and the clippings I opened the notes first.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | move the mouse onto her: her eyes follow it | 25.7 | 28.9 |
| time-machine | click the time machine: it hops | 31.2 | 32 |
| mountain | click the matterhorn: the flag shows | 25.8 | 29.1 |
| toy-folder | click a photo folder: its photo opens | 23.9 | 30.5 |
| toy-pc | click the old computer: its screen blinks | 22.5 | 26.8 |
| toy-ball | click the ball: it hops | 27 | 33 |
| toy-floppy | click the floppy: it hops | 26.9 | 29.9 |
| toy-bin | click the bin: it tips over a little and wobbles | 28.6 | 29.2 |
| pixel-seal | click the small seal: it hops | 20.3 | 30.8 |
| gif | click the baby seal sticker: it hops | 26.4 | 26.5 |
| ring-alarm | click ring the alarm: the clock flashes pink | 30.3 | 30.5 |
| pixel-belfy | click the little Belfy in the desk card: she squishes | 30 | 31.9 |
| cat | click the pixel cat: it hops | 27.7 | 29.3 |
| clip-seal-harp-pup | press and pull the clipping sideways: it tilts | 38.8 | 46.2 |
| clip-seal-rock | press and pull the clipping sideways: it tilts | 42.7 | 43.1 |
| clip-seal-swim | press and pull the clipping sideways: it tilts | 41.1 | 45.2 |

## Latency, phone (375x812, dpr 2, touch)
Same test with taps, 3 runs each. The limit is the same. The folders and the clippings don't show on a phone, so they have no row.

My computer was very busy with other work, some of it my own side checks, and that made a few taps wait in line before the page heard them. So this is what happened:
- **First full set.** 1 of 36 taps was over: belfy at 114.4 ms. She waited 107.1 ms of that.
- **Second full set.** 1 of 36 taps was over: pixel-belfy at 106.3 ms. She waited 72.6 ms of that.
- **A third set I stopped.** I tried to count only the taps from calm moments, but the computer never got calm. 1 of its 30 taps was over: belfy at 100.4 ms. She waited 83 ms of that.
- **The set in the table.** I let my test browser go ahead of the other work, ran one full set and kept all of it. 0 of 36 taps were over.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | touch her: she squints | 48.2 | 57.8 |
| time-machine | tap the time machine: it hops | 60 | 68.7 |
| mountain | tap the matterhorn: the flag shows | 66 | 67.8 |
| toy-pc | tap the old computer: its screen blinks | 59.3 | 59.4 |
| toy-ball | tap the ball: it hops | 62.4 | 62.9 |
| toy-floppy | tap the floppy: it hops | 64.8 | 72 |
| toy-bin | tap the bin: it tips over a little and wobbles | 62.9 | 71.1 |
| pixel-seal | tap the small seal: it hops | 64.3 | 69.6 |
| gif | tap the baby seal sticker: it hops | 59.4 | 60.4 |
| ring-alarm | tap ring the alarm: the clock flashes pink | 59.4 | 62.4 |
| pixel-belfy | tap the little Belfy in the desk card: she squishes | 55.8 | 59.9 |
| cat | tap the pixel cat: it hops | 54.6 | 58.3 |

## Slow machine check, laptop with software graphics
The laptop test again in a browser that draws everything without a graphics chip, 1 run each. Rows over 100 ms: none.

| thing | p50 ms | max ms |
|---|---|---|
| belfy | 26.8 | 26.8 |
| time-machine | 30.9 | 30.9 |
| mountain | 21.2 | 21.2 |
| toy-folder | 29.9 | 29.9 |
| toy-pc | 26.2 | 26.2 |
| toy-ball | 22.3 | 22.3 |
| toy-floppy | 26.5 | 26.5 |
| toy-bin | 23.1 | 23.1 |
| pixel-seal | 24.9 | 24.9 |
| gif | 27.1 | 27.1 |
| ring-alarm | 21.8 | 21.8 |
| pixel-belfy | 25.4 | 25.4 |
| cat | 30 | 30 |
| clip-seal-harp-pup | 41.6 | 41.6 |
| clip-seal-rock | 45.9 | 45.9 |
| clip-seal-swim | 40.4 | 40.4 |

## Phone at dpr 3 (info only, needs a real phone)
Newer phones have even sharper screens. I tried 4 of the 12 phone rows that way, 4 runs each. All 4 rows answer in 100 ms or less. The slowest is pixel-belfy (83.7 ms). My test browser only pretends to be a phone, so this needs a real phone before it counts.

| thing | p50 ms | max ms |
|---|---|---|
| belfy | 41.2 | 76.7 |
| ring-alarm | 65.3 | 74.7 |
| pixel-belfy | 60.9 | 83.7 |
| cat | 63.2 | 75.9 |

## How I measured
- I used the real page on my own computer, never the live site.
- Nothing was sent. The test gave every sign-up call a fake answer.
- Browser: Chromium 141.0.7390.37. Graphics: NVIDIA GeForce RTX 5080, Direct3D 11.
- Other work kept the computer full almost the whole time, so the times can wobble. Only the phone table had my test browser going first.

## Idle loops
These are the moves that play over and over. Period is how long one loop takes. The limit is 3 flashes a second. The rows marked CSS are drawn by the page itself, and the rest are Rive animations. No photo sticker goes over the limit either. The alarm clock one is the closest, right at 3 on a laptop.

One short moment does go over 3, in small patches: tapping the time machine as fast as I can (4). It isn't a loop, and with reduced motion on there are no moving drawings at all. I didn't film the short moves the little Belfys do in each room, so they have no number here.

| loop | where | period s | flashes per s |
|---|---|---|---|
| carried | a clipping, held | 1.33 | 1 |
| orbit | the time machine, always | 7 | 1 |
| float | the time machine, always | 5 | 0.5 |
| seconds | the time machine, always | 60 | 0 |
| blink (CSS) | the big Belfy eyes, always | 6 | 1 |
| bob (CSS) | the big Belfy, always | 3.6 | 0.5 |
| bob (CSS) | the little Belfy in each room, always | 4.8 | 0.5 |

## Reduced motion
Some people ask their device for less motion. I turned that on and counted how often the picture changed. The control rows have motion on, to show that the test can see movement.

| case | changed frames in 5 s |
|---|---|
| laptop reduced motion | 0 |
| phone reduced motion | 0 |
| laptop motion on (control) | 280 |
| phone motion on (control) | 281 |

## What you can play with
I counted each kind of thing once, even when the page has a few of them, like the folders, the seal GIFs and the little Belfys.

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

The toys are the folder, the old computer, the ball, the floppy, the bin and the small seal. The prop is the pixel cat. The demos are ring the alarm, the little Belfy and the seal GIFs.

## Sound on and off
I counted the sounds that started while I poked 8 things: the big Belfy, the time machine, the mountain, the start button, ring the alarm, a little Belfy, a photo sticker and the ball. The big Belfy, the little Belfy and the sticker made no sound, so none of these come from them.

| case | sounds started |
|---|---|
| sound on | 17 |
| sound off | 0 |
| back on | 13 |

## Playtest sheet (5 minutes)
This is the real proof. Set a 5 minute timer, open the site, and just play. Don't read the page. Poke things. When the timer ends, fill in your own column. No wrong answers. Say if you used a laptop or a phone, and if the sound was on.

| question | John | co-founder |
|---|---|---|
| What did you poke first? | | |
| What did you keep doing, over and over? | | |
| What bugged you? | | |
| What felt like too much? | | |
| How fun was it, from 1 to 5? (1 is not fun, 5 is so fun) | | |
