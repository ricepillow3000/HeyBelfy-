# Does a bad sensor reading make Belfy run into walls?

A little. Bad readings make her back away from nothing. Most of her wall touches happen without them.

Her code treats one bad reading as a wall right in front. She then flies backward for 1.2 seconds, and she can't see behind her.
The sim gives her a bad reading 1 time in 100. That number is a guess. Nobody has measured it on the real sensor.

## What I measured

Her real code (`belfy_pico.ino`), her own brain, 40 practice houses, 3 minutes in each, the same houses every time.
Backing is how much of her awake time she spends flying backward.

| Bad readings | Backing | Backing with nothing near | Wall touches per trip | Hard hits | Floor seen |
|---|---|---|---|---|---|
| none | 14% | 0% | 3.4 | 0 | 3.9 m2 |
| 1 in 1000 | 18% | 3% | 4.2 | 0 | 3.9 m2 |
| 1 in 100 | 37% | 21% | 5.1 | 0 | 3.9 m2 |
| 1 in 1000, with the fix | 14% | 0% | 3.8 | 0 | 4.0 m2 |
| 1 in 100, with the fix | 11% | 0.3% | 3.8 | 0 | 4.0 m2 |

- Touches move around a lot from house to house, about 0.5 either way on each average. At 1 in 100, bad readings add 1.7 touches (give or take 0.55) and the fix takes away 1.3 (give or take 0.5). At 1 in 1000 the change is too small to be sure of.
- The pretend Pico says the same: 15%, 17% and 41% backing, and 2.9, 3.4 and 3.8 touches.
- "Nothing near" means no good reading under 45 cm in the last 1.3 seconds.

## What limits each number

- **Backing.** Two sensors read 25 times a second each, so 1 in 100 is a bad reading every 2 seconds, and each one costs 1.2 seconds. That works out to about 37% of her awake time if every room were empty.
- **Touches.** With no bad readings, about half happen while she flies backward, where she has no sensor. The draft isn't the main cause: with no draft, 20 houses still gave 2.8 touches, against 3.2 with it.
- **Hard hits.** Zero in all 320 trips. Her brain flies too slowly to hit anything faster than 6 cm a second.
- **Floor.** She is slow and coasts half the time, so 3 minutes sets the limit, not the sensor.

## The fix

`two-in-a-row.patch` touches 3 lines of code and the safety rule written at the top of the file. It is NOT applied. John decides.

- One bad reading is skipped. She keeps the last good distance, which is less than 0.1 seconds old.
- Two bad readings in a row still count as a wall, and she backs away.
- One real close reading still turns her around right away.
- A sensor that only sends bad readings still stops her half a second after its last good one. That timer is the same as before.

To try it: `git apply sim/runs/real_body/proof/bad-readings/two-in-a-row.patch`

## How often does the real sensor do this? Not measured

- The progress notes from Dec 21 and 22 have no count of bad readings. The first beep program printed 9999 for them, so it couldn't show any.
- ST's manual (UM2356, table 4, pololu.com/file/0J1507/VL53L1X-UM2356.pdf) says status 5 means the sensor's hardware or laser failed. It gives no rate.
- The Pololu library on John's laptop (1.3.1) gives "None" for a code it doesn't know, which a scrambled message on the wire could cause. Her code turns that into 0 too.

To count them on the real board, before loading the fix, with the motors off:

    python sim/runs/real_body/count_zeros.py --ip HER_ADDRESS

It takes 5 minutes and only asks for `/status`, so it can't move her. Keep everything 10 cm or more from the sensor.
Put the share it prints into `body.json` as `sensor_broken_rate`, and the pretend Pico uses it.

## Run it again

`PY` is the sim's python. Every flight is in test time with fixed seeds, so the numbers come out the same.

    cd sim/runs/real_body/proof/bad-readings
    PY=C:/path/to/sim/.venv/Scripts/python.exe bash firmware_check.sh     (compare with firmware_check.txt)
    python measure.py --code pretend --houses 40 --save new.jsonl
    python measure.py --code ino --houses 40 --save new.jsonl
    python measure.py --code fixed --rates 0.001 0.01 --houses 40 --save new.jsonl
    python measure.py --code ino --rates 0 --houses 20 --draft 0
    python pairs.py new.jsonl                                              (compare with output.txt)

The first two runs in output.txt are from before I added the draft to the top line, so only that line looks different.
