# Do our practice homes look like real homes to her?

The walls look right, the air and the doors don't. From a random spot her nose meets something after 1.09 m in our homes, and after 0.93 and 1.04 m in the two real Swiss flats we have (real walls, our furniture).

I counted 500 whole houses (level 9, homes 43000 to 43499) with `count_homes.py`.

| What | Ours | Real | How far off | Matters to her |
|---|---|---|---|---|
| Where air goes | one straight wind, through every wall | none goes through a wall | wrong kind of air | A lot. Fixed here |
| Air speed | 0.05 m/s in every room | middle 0.042 bedroom, 0.102 kitchen. One home went from 0.015 to 0.081 with its air system on ([6 homes, 1989](https://www.osti.gov/biblio/6406023)) | right on average, half of a kitchen's | A lot. She hits hard at 0.10 |
| Gusts | none | speed swings 20 to 55% at head height ([20 spaces, not homes](https://www.aivc.org/node/15436)) | missing | Not tested |
| Door gap | 0.90 m, always | a bedroom door is most often [30 inches](https://www.marvin.com/blog/best-interior-door-size-for-home), and an open door [takes about 2](https://www.corada.com/documents/24-cfr-100-supp-fhag/requirement-3-usable-doors), so 0.71 m (worked out). Single door holes in the two flats: 0.71 to 0.92 m | 19 cm too wide | A lot between rooms: she's 0.70 m wide. Almost nothing in a 3 minute trip |
| Doors shut | 0 of 1,500 | 55% of 200 people sleep with the bedroom door shut ([Sharpe 2015, told in Few 2021](https://discovery.ucl.ac.uk/10159931/1/1_C39.pdf)) | missing | Some |
| Windows, mirrors | none | glass is at least 8% of floor area by [code](https://lawfilesext.leg.wa.gov/Law/WAC/WAC%20%2051%20%20TITLE/WAC%20%2051%20-%2051%20%20CHAPTER/WAC%20%2051%20-%2051%20-0303.htm), with exceptions. The two flats have 7 and 8 m of window at her height | missing | Probably a lot. Nobody has tested her sensor on glass |
| Dark or shiny things | none marked | I found no count | unknown | See SENSOR.md on `john/real-sensor` |
| Floor under furniture | 21% | 30 to 32% ([359 US homes, 1976](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir80-2155.pdf)) | a third too empty | Some |
| Things tall enough to touch her | 16% of the floor | I found no count | unknown | Some |
| Bedroom size | 18.1 m2, most from 14.4 to 21.4 | 13.0 to 18.5 m2 in the two flats, 29 m2 for the main bedroom in a new US home ([builders' guesses, 2018](https://www.nahb.org/-/media/224EC507D1B94735B1BDBC6C39B1E8E6.ashx)) | close | Little |

## What I fixed, and what changed

With `swirl=True` each room gets its own slow whirl that runs along the walls and turns around every 30 to 120 s. It's off by default, and with it off she flies exactly as before. It moves as fast on average as the old wind. The shape is a guess: I found nobody who measured it in a home.

300 new homes, flown twice each at each speed, with the 95% range:

| Air | What | Straight wind | Swirl | Change |
|---|---|---|---|---|
| 0.05 | Floor seen, m2 | 4.676 +-0.171 | 4.944 +-0.175 | 0.267 +-0.176 |
| 0.05 | Time touching something | 6.2 +-1.1% | 3.7 +-0.9% | -2.5 +-1.1% |
| 0.05 | Hard hits a trip | 0.003 +-0.007 | 0.020 +-0.016 | 0.017 +-0.017 |
| 0.10 | Floor seen, m2 | 4.645 +-0.213 | 5.150 +-0.214 | 0.505 +-0.263 |
| 0.10 | Time touching something | 29.7 +-1.9% | 10.9 +-1.2% | -18.9 +-2.1% |
| 0.10 | Hard hits a trip | 0.140 +-0.041 | 0.997 +-0.124 | 0.857 +-0.127 |

By my rule, yes, the air changes what she does. The old wind held her on walls. She felt air of the same speed both ways, to 0.001 m/s in the main run and 0.004 in the other.

At 0.10 m/s, about a real kitchen, 58% of trips had a hard hit, not 13%. So the old wind made faster air look safer than it may be. The swirl isn't even: it blows over 1.5 times its average about a fifth of the time. I haven't split how many hits come from those fast spots and how many from the turning.

## Not proven

- Real homes swirl like this. A smoke stick or a floating thread in a real room would check it.
- She clears a 0.71 m door. On paper she has 1 cm to spare in all. Tape-measure the balloon and the doors.
- Doors matter little in 3 minutes: over 60 homes, shutting them all moved floor seen by 0.03 m2. That was a quick look, not a judged run.

## A dataset worth a yes from John

[Swiss Dwellings v3](https://zenodo.org/records/7788422): 45,176 real flats, 932 MB, CC BY 4.0. It would give real door holes, rooms and windows. It has no loose furniture. HM3D has 1,000 scanned homes but is for non-commercial research only. HouseExpo (MIT) lists no doors.

## The rule, written before any judged flight

Question: today our air is one straight wind that blows through every wall. Real air turns at walls. Does that change what she does?

- Homes 44000 to 44299, whole houses (level 9), never flown before. I looked at 43000 to 43103 while I chose what to fix.
- Each home flies twice, from the same start, for 180 s: `swirl` off, then on. The simple pilot, her front sensor only, today's `body.json`.
- The main run is at 0.05 m/s of air. It changes what she does if the 95% range of on minus off leaves out 0, for floor seen or for share of time touching something. If it doesn't, I say it doesn't.
- The air she feels must be about as fast both ways, within 0.005 m/s. If it isn't, the test isn't fair and I say so.
- A second run at 0.10 m/s counts hard hits. I report it, but the main run decides.
- The code doesn't change after this. Run: `python air_race.py 44000 44299 0.05`, then the same with `0.10`.
