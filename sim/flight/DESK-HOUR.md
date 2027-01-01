# The desk hour: real numbers for Belfy

She has never flown, and every body number in the simulator is a guess. This hour swaps the first ones for real ones. Do the tests in order. Fill in the blanks, then paste `HARDWARE UPDATE` and your numbers to Claude.

**What matters most** (simulated, best brain, normal score about 1.7 rooms):

| What | If it's bad | She loses | Test |
|---|---|---|---|
| False zeros | 1 in 100 | 1.20 rooms | 1 |
| Moving air | 10 cm/s | 1.14 rooms | 3 and 4 |
| Slow turning | 0.14 rad/s, not 0.52 | 0.57 rooms | 5 |
| Quick push | 0.35, not 0.25 | 0.54 rooms | 6, waits for motors |
| Her weight | either end of our guess | too small to see | 2, but test 4 needs it |

**You need:** Belfy on her USB cable, the 2 balloons, a kitchen scale that shows grams, a mug, coins, tape, string, paper, a phone, a tape measure, and orange and green stickers or paper.

**Before you start**
- Test 2 needs the balloons **empty first, then full and tight**. Soft balloons give wrong numbers.
- No scale? Skip test 2. Her weight and drag stay guesses, and the rest still works.
- No motors or flippers yet? Skip test 6. Nothing else needs them.

## 1. Count false zeros (5 minutes, works today)

1. Plug in her USB cable and wait for the green light.
2. Point her nose at a plain wall 1 m away.
3. Move everything else 10 cm or more from the sensor.
4. On the laptop, run `sim/.venv/Scripts/python.exe sim/runs/real_body/count_zeros.py`.
5. Wait 5 minutes.
6. Write down the `front` line.

Looks: ______ Zeros: ______

**How many times:** once. Five minutes is up to 7,500 readings. If none is 0, false zeros are very likely rarer than 1 in 2,500 (worked out).

## 2. Weigh her lift (10 minutes)

1. Weigh both **empty** balloons together: ______ g
2. Have them filled, then wait 1 hour indoors.
3. Tape one on top of the other.
4. Read the room's temperature: ______ °C
5. Look up the air pressure in a weather app: ______ hPa
6. Look up how high your home is above the sea: ______ m
7. Turn off fans, heat and AC.
8. Weigh the mug and the string: ______ g
9. Tie the balloons to the mug. They float above it and touch nothing.
10. Read the scale again: ______ g
11. Do steps 8 to 10 two more times: ______ and ______, ______ and ______

**How many times:** 3. That's good to about 1 g out of 52 (worked out for a scale that shows whole grams).

## Get ready to film (15 minutes)

1. Tape a 3 cm orange circle under her nose side.
2. Tape a 3 cm green circle under her tail side, 30 cm away, middle to middle. Write the real distance: ______ cm
3. Tape her Pico, buzzer and sensor on, unplugged.
4. Tape coins under her middle until she hovers for 1 minute at chest height. Use bits of paper for the last bit.
5. Shut the doors. Fans, heat and AC stay off. Wait 10 minutes.
6. Put 2 tape marks on the floor, 1 m apart. The phone will lie in the middle, its long side pointing at both marks.
7. Tape around the phone's spot, so it goes back to the same place.

**A short try-out film first.** The screen will be against the floor, so you check the picture afterwards.

1. Press record, normal 1x lens.
2. Lay the phone in its spot, back camera up.
3. Hold her at chest height over one mark for 5 seconds.
4. Hold her over the other mark for 5 seconds.
5. Pick up the phone and stop the film.
6. Watch it. You should see both circles over both marks, whole and sharp.
7. If not, move the marks closer to the phone and try again.

**Now the real film.** Tests 3, 4 and 5 all go in this one.

1. Put a clock that shows seconds where you can see it. Your phone is busy.
2. Turn on airplane mode, so a call can't stop the film.
3. Press record. Use normal 1080p, because 4K takes 4 times as long to read.
4. Lay the phone in its spot, back camera up. Don't touch it again until test 5 is done.

Each time you let her go, say **"go"** out loud at that moment. Stay quiet the rest of the time.

## 3. Is the room still? (10 minutes)

1. Hold her still over the phone for 60 seconds.
2. Let go without a push and say "go".
3. Step back 2 m, slowly.
4. After 30 seconds, look which spot on the floor she's above.
5. After 60 more seconds, look again. How far did she go? Use the marks to judge: ______ cm
6. Do it once more: ______ cm

**Use the bigger one.** 10 cm or less: go on. 10 to 60: wait 5 minutes and try again, then go on and write it down. More than 60: find the warm or cold spot, or use another room.

**How many times:** 2. This is only a check. The air number for the simulator comes from test 4.

## 4. Glide her (15 minutes, same film)

1. Hold her still over one mark, nose pointing at the other mark.
2. Push her nose first, about a hand's width a second. Let go and say "go".
3. Step back. Don't touch her for 15 seconds.
4. Steady her and wait 30 seconds.
5. Do the same from the other mark, tail first.
6. Go on until you have 3 each way.

Tick each one. Write "bad" if you bumped her or forgot to say "go", and do that one again at the end.

Nose ____ Tail ____ Nose ____ Tail ____ Nose ____ Tail ____ Again: ______

**How many times:** 6. That puts her drag within about 16%, or 33% if the air changes a lot between pushes (simulated).

## 5. Twist her by hand (10 minutes, same film)

1. Hold her still over the phone.
2. Turn her on the spot, a quarter turn in about 3 seconds. Let go and say "go".
3. Step back. Don't touch her for 65 seconds.
4. Steady her and wait 30 seconds.
5. Twist her the other way.
6. Go on until you have 2 each way.
7. Pick up the phone and stop the film.
8. Copy the film to the laptop with a cable. Its name: ______

Left ____ Right ____ Left ____ Right ____ Again: ______

The script reads two times from each twist: how long she takes to slow to half speed, and then to a quarter. You don't need a stopwatch. If the second time is 1.4 times the first, our turning rule fits. If it's the same or twice as long, our rule is wrong.

**How many times:** 4. More films don't help, because how hard she is to turn is still a guess (simulated).

## 6. Old quick push or new? WAIT for motors and flippers

Don't do this one yet. She also has to pass [PARTS-DAY](../../hardware/prototype-1/PARTS-DAY.md) parts 1 to 8 first.

1. In the board program on main, change `POWER_SHARE` from 0.25 to 0.35 and load it. That is her old push.
2. Tape an X on the floor, with 2.5 m clear in front.
3. Hold her still above the X.
4. Let go and hold `w` for 30 seconds.
5. Measure from the X to the floor under her middle.
6. Do that 3 times.
7. Change it back to 0.25, the new push on main, load it and do it 6 times.
8. Load 0.35 again and do it 3 more times. Put 0.25 or 0.35 back at the end, whichever went further.

| | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| 0.35, cm | ____ | ____ | ____ | ____ | ____ | ____ |
| 0.25, cm | ____ | ____ | ____ | ____ | ____ | ____ |

**How many times:** 6 each. If 0.25 really is better, 6 tries showed it in 58 of 60 pretend robots, and 3 tries in only 26. That's with 22 by 15 cm flippers. Smaller ones need more tries.

## For Claude

1. Put his numbers in a `notes.json`, laid out as in the top of `desk_hour.py`. Leave out anything he didn't measure. Never fill a blank with a guess.
2. You find the seconds, not John. Run `ffmpeg -i FILM -af silencedetect=noise=-30dB:d=2 -f null -`. Each `silence_end` is a sound, so maybe a "go". If it finds too many or too few, change the -30.
3. Look at the pictures from 1 second before each "go" to 2 seconds after. The letting go is the first picture where no hand touches her. If you can't tell, pick the later one. 2 seconds late costs almost nothing. 1 second early makes her drag read about 8% low (simulated).
4. Match them to his ticks. The ones from test 3 come first, 2 or more. Leave those out, and the bad ones too.
5. Write each push as `["glide", film, go, go + 12]` and each twist as `["spin", film, go, go + 60]`. Stop sooner if she's touched. The script refuses a film without both seconds.
6. Run `sim/.venv/Scripts/python.exe sim/flight/desk_hour.py notes.json`. It prints the lines to change in `body.json` and how far each is from today's guess. It never changes the file.

| It fills | From | Still a guess inside it |
|---|---|---|
| `zeros` | 1 | nothing |
| `mass` | 2 | the air she drags along, 35 to 55% |
| `cda` | 2 and 4 | the same, and `crawl` |
| `air` | 4 | nothing, but it's one room in one hour |
| `yaw` | 5 | `inertia`. If you change one, change both |

- Does it work? I filmed 100 pretend robots the way this page says, with 1 to 4 seconds of hand before each letting go. The hidden number was inside the range this often: `zeros` 97, `mass` 95, `cda` 100, `yaw` 95, `air` 99. It named the right turning rule every time. All simulated. It has never read a film of the real Belfy.
- The saved exam homes keep their own old bodies, so a new `body.json` changes practice and not the exam. Change both.
- These are bare balloons. Measure again on the body that flies.
- The losses at the top come from the night of 30 December: `gaps/RESULTS.md` and `research2/transfer/NOTES.md` in the vault notes.
