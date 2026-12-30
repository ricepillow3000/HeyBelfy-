# Is the desk fun? The proof, measured on the new page

## Read this first
These numbers are stand-ins. The real proof is the playtest sheet at the bottom, where my co-founder and I poke the page for 5 minutes and fill it in. A script can't tell us if it's fun.

I measured everything again on 27 Dec 2026, on the Windows 98 desk with the new toys and no mountain. Later that day I fixed the alarm clock sticker and counted only that one again. Then I drew a phone with a send button, and timed only that one, on the page before I saved it. On 30 Dec 2026 I made the alarm ring on a drawn phone until you find Belfy, so I timed both alarm buttons again and counted the sounds again.

- **Laptop.** All 13 rows answer in 100 ms or less. The slowest is belfy (31.5 ms).
- **Phone.** All 13 rows answer in 100 ms or less. The slowest is pixel-belfy (77.8 ms).
- **Slow machine, no graphics chip.** All 13 rows answer in 100 ms or less. The slowest are ring-alarm and alarm-phone (32 ms). This one is only a worst case, so it can't fail the page.
- **Loops.** None in the list flashes more than 3 times a second. The highest is 1.5. The alarm clock sticker went over at 3.5, so I slowed it down. Now it's at 1.
- **Reduced motion.** The page holds still on both sizes.
- **Sound.** Off means off. It stays off after a reload.

## Latency, laptop (1440x900)
This is how long the page takes to show a change after I poke it. p50 is the middle run and max is the slowest one, 3 runs each. The limit is 100 ms. The notes pop-up has no cat, clippings or taped photos at this size, so they have no row.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | move the mouse onto her: her eyes follow it | 28.6 | 31.5 |
| time-machine | click the time machine: it hops | 25.7 | 26.3 |
| toy-folder | click a photo folder: its photo opens | 19.8 | 22.2 |
| toy-pc | click the old computer: it hops | 19.1 | 30.3 |
| toy-mine | click the mine: it hops | 24.6 | 25 |
| toy-floppy | click the floppy: it hops | 23.9 | 30.1 |
| toy-bin | click the bin: it tips over a little and wobbles | 25.5 | 28.6 |
| pixel-seal | click the small seal: it hops | 21.5 | 24.8 |
| gif | click the baby seal sticker: it hops | 21.6 | 23.7 |
| ring-alarm | click ring the alarm: the clock flashes pink | 16 | 16 |
| alarm-phone | click the ringing phone: it says there's no off button | 16 | 16 |
| pixel-belfy | click the little Belfy in the desk card: she squishes | 23.5 | 28.5 |
| phone | click send on the drawn phone: Belfy's old message goes away and the fish leaves again | 27.8 | 30.9 |

## Latency, phone (375x812, dpr 2, touch)
Same test with taps, 3 runs each. The limit is the same. The folders and the clippings don't show on a phone, so they have no row. This is the first full set I ran, and I kept all 33 taps. The phone row is from later, with 3 taps of its own, and so are the two alarm rows. None was over 100 ms.

| thing | what I did | p50 ms | max ms |
|---|---|---|---|
| belfy | touch her: she squints | 58.1 | 63 |
| time-machine | tap the time machine: it hops | 56 | 65.3 |
| toy-pc | tap the old computer: it hops | 55 | 62.3 |
| toy-mine | tap the mine: it hops | 60.3 | 62.5 |
| toy-floppy | tap the floppy: it hops | 56.4 | 63.7 |
| toy-bin | tap the bin: it tips over a little and wobbles | 58.6 | 60.2 |
| pixel-seal | tap the small seal: it hops | 61.8 | 63.1 |
| gif | tap the baby seal sticker: it hops | 60.2 | 61.6 |
| ring-alarm | tap ring the alarm: the clock flashes pink | 24 | 24.1 |
| alarm-phone | tap the ringing phone: it says there's no off button | 16 | 48 |
| pixel-belfy | tap the little Belfy in the desk card: she squishes | 61.6 | 77.8 |
| phone | tap send on the drawn phone: Belfy's old message goes away and the fish leaves again | 59.4 | 62.1 |
| cat | tap the pixel cat: it hops | 60.3 | 64.6 |

The swimming seal sticker is new, so I poked it on its own too, 3 runs each: 30.2 ms in the middle and 31.8 ms at the slowest on a laptop, 64.1 ms and 75.5 ms on a phone. The gif rows are the baby seal.

## Slow machine check, laptop with software graphics
The laptop test again in a browser that draws everything without a graphics chip, 1 run each. Rows over 100 ms: none.

| thing | p50 ms | max ms |
|---|---|---|
| belfy | 22.1 | 22.1 |
| time-machine | 28.1 | 28.1 |
| toy-folder | 28.8 | 28.8 |
| toy-pc | 21.7 | 21.7 |
| toy-mine | 22.3 | 22.3 |
| toy-floppy | 20 | 20 |
| toy-bin | 23.2 | 23.2 |
| pixel-seal | 29.1 | 29.1 |
| gif | 17.8 | 17.8 |
| ring-alarm | 32 | 32 |
| alarm-phone | 32 | 32 |
| pixel-belfy | 30.3 | 30.3 |
| phone | 23.5 | 23.5 |

## Phone at dpr 3 (info only, needs a real phone)
Newer phones have even sharper screens. I tried 4 of the 13 phone rows that way, 4 runs each. All 4 rows answer in 100 ms or less. The slowest is pixel-belfy (79.4 ms). My test browser only pretends to be a phone, so this needs a real phone before it counts.

| thing | p50 ms | max ms |
|---|---|---|
| belfy | 51.2 | 67 |
| ring-alarm | 16 | 24.1 |
| pixel-belfy | 60.2 | 79.4 |
| cat | 60.2 | 64.1 |

## How I measured
- I used the real page on my own computer, never the live site. It was the page saved as bb06c486.
- Nothing was sent. The test gave every sign-up call a fake answer.
- Browser: Chromium 141.0.7390.37. Graphics: NVIDIA GeForce RTX 5080, Direct3D 11.
- The two alarm buttons came later, with a newer browser (Chrome 159) and Chrome's own timer. That timer counts in steps of 8 ms and skips anything under 16, so 16 means 16 or less. Don't compare those rows with the others.
- Other work kept the computer busy for most of it, so the times can wobble.
- I did not measure the sizes in between. On a small laptop or a short window the notes still have the cat and the clippings, and I haven't timed them there on the new page.

## Idle loops
These are the moves that play over and over. Period is how long one loop takes. The limit is 3 flashes a second. The rows marked CSS are drawn by the page itself, and the rest are Rive animations. I counted the 9 stickers from their own files, at the size the page shows them.

- **Alarm clock sticker, laptop.** 1 flash a second at most, at 135 by 107. It was 3.5, over my limit, so now it changes 5 times a second and has no white box. On a phone I counted 0.
- **Swimming seal sticker, new.** 0.5 on both sizes.
- **The other 7 stickers.** 2 or less.
- **The ringing alarm.** I didn't film this one. I worked its numbers out from how often each move repeats. The shake only tilts the phone, so I count it as 0 flashes.
- **A held clipping.** Some of my films gave 1 and some gave 1.5. I don't know why, so the list has the higher one.

One short moment does go over 3, in small patches: tapping the time machine as fast as I can (4). It isn't a loop, and with reduced motion on there are no moving drawings at all. I didn't film the short moves the little Belfys do in each room, so they have no number here.

| loop | where | period s | flashes per s |
|---|---|---|---|
| carried | a clipping, held | 1.33 | 1.5 |
| orbit | the time machine, always | 7 | 1 |
| float | the time machine, always | 5 | 0.5 |
| seconds | the time machine, always | 60 | 0 |
| blink (CSS) | the big Belfy eyes, always | 6 | 1 |
| bob (CSS) | the big Belfy, always | 3.6 | 0.5 |
| bob (CSS) | the little Belfy in each room, always | 4.8 | 0.5 |
| flash (CSS) | the 7:00 on the alarm phone, only while it rings | 0.8 | 1.25 |
| shake (CSS) | the alarm phone, only while it rings | 0.8 | 0 |
| beep (CSS) | the two drawn sound waves, only while it rings | 0.8 | 1.25 |

## Reduced motion
Some people ask their device for less motion. I turned that on and counted how often the picture changed. The control rows have motion on, to show that the test can see movement.

| case | changed frames in 5 s |
|---|---|
| laptop reduced motion | 0 |
| phone reduced motion | 0 |
| laptop motion on (control) | 296 |
| phone motion on (control) | 282 |

## What you can play with
I counted each kind of thing once, even when the page has a few of them, like the folders, the seal GIFs and the little Belfys.

| thing | laptop | phone |
|---|---|---|
| toys | 6 | 5 |
| clippings | 0 | 0 |
| props | 0 | 1 |
| time machine | 1 | 1 |
| belfy | 1 | 1 |
| demos | 5 | 5 |
| total | 13 | 13 |

The toys are the folder, the old computer, the mine, the floppy, the bin and the small seal. The prop is the pixel cat, and it only shows on the phone here. The clippings show on neither of these two sizes. The demos are ring the alarm, the alarm phone, the little Belfy, the seal GIFs and the drawn phone with the send button.

## Sound on and off
I counted the sounds that started while I poked 8 things: the big Belfy, the time machine, the start button, ring the alarm, a little Belfy, the baby seal sticker, the swimming seal sticker and the mine. The Belfys and the stickers made no sound, so none of these come from them. The alarm is one ringtone that plays over and over, so it counts as 1. With the sound off it still runs, but you can't hear it, so I count it as 0.

| case | sounds started |
|---|---|
| sound on | 5 |
| sound off | 0 |
| back on | 5 |

## Playtest sheet (5 minutes)
This is the real proof. Set a 5 minute timer, open the site, and just play. Don't read the page. Poke things. When the timer ends, fill in your own column. No wrong answers. Say if you used a laptop or a phone, and if the sound was on.

| question | John | co-founder |
|---|---|---|
| What did you poke first? | | |
| What did you keep doing, over and over? | | |
| What bugged you? | | |
| What felt like too much? | | |
| How fun was it, from 1 to 5? (1 is not fun, 5 is so fun) | | |
