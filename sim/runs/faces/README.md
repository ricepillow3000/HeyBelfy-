# Can Belfy read a face?

Partly. She reads happy and neutral faces well. She misses most sad faces and almost every angry face. She can't say tired at all.

In round 2, a mixed reader that adds enet read far more sad and angry faces than her reader on 553 new phone photos, and it passed the bar I wrote down first. It still gets only about 1 in 3 sad or angry faces right, and it is not in Belfy yet. See "Round 2" below.

In round 3 she read the made up people in John's film. She read 7 of the 8 faces well enough. Person b's sad face missed the bar, so the round is a FAIL. See "Round 3" below.

## What I tested

- Belfy's feeling reader, `sim/eyes/eyes.py`. It finds a face, then picks 1 of 7 feelings.
- 508 photos of 127 real people from the V_Expression photo set. Each person made a happy, a sad, an angry and a neutral face.
- Nothing in Belfy was tuned on these photos.

## What I found

| true face | Belfy read it right | a blind guess |
|---|---|---|
| happy | 117 of 127, 92% | 14% |
| neutral | 111 of 127, 87% | 14% |
| sad | 38 of 127, 30% | 14% |
| angry | 8 of 127, 6% | 14% |

- She found a face in all 508 photos.
- A blind guess here means picking 1 of the 7 feelings at random. For all 508 photos together, always saying neutral would score 25%, and she scores 54%.
- Sad faces most often read as neutral, 66 of 127.
- Angry faces most often read as surprised, 66 of 127. For angry she does worse than a blind guess.
- The full tables, with the 95% ranges, are in `report.txt`. Every photo's answer is in `results.json`.
- `right_and_wrong.png` shows the first 3 right and the first 3 wrong photos for each face, picked by file name.

## Not proven

- Tired. The reader has no tired feeling, so Belfy can never say tired.
- Real rooms. These are studio photos: straight on, bright light, acted faces. A webcam in a dim room is untested.
- The robot. The laptop code in `hardware/prototype-1/laptop/face_lock.py` only finds a face to steer toward. It never reads the feeling.
- Her brain. In the sim, the brain's happy, sad, neutral and no_face senses are always zero today (`sim/python/belfy_env.py`, lines 38 and 541).
- The model's makers don't list the photos they trained on. These photos went public in December 2025, after the July 2022 model. The camera says they were taken in 2018, so I can't fully rule out that the model saw some of them.

## Can another open reader do better?

Not yet. I tried 3 open face readers that run on a laptop. None passed the bar I wrote down and pushed first, in `PREREG.md`, so Belfy keeps her reader for now. Each reader ran once, and nothing was tuned on these photos.

| reader | happy | sad | angry | neutral | all 508 | passes? |
|---|---|---|---|---|---|---|
| today, `eyes.py` | 92.1% | 29.9%, range 22.6% to 38.4% | 6.3%, range 3.2% to 11.9% | 87.4% | 53.9% | this is the bar |
| ferplus | 85.0% | 0.0%, range 0.0% to 2.9% | 15.0%, range 9.8% to 22.2% | 100.0% | 50.0% | no |
| vit | 59.1% | 7.1%, range 3.8% to 12.9% | 33.9%, range 26.2% to 42.5% | 97.6% | 49.4% | no |
| enet | 75.6% | 55.1%, range 46.4% to 63.5% | 36.2%, range 28.4% to 44.9% | 70.9% | 59.4% | no |

FAIL.

### THE ANATOMY OF THE FAILURE

- ferplus and vit read almost every sad face as neutral, 125 and 117 of 127. Both learned from FER2013, a set of small gray web photos. My guess is that these acted studio faces are milder than those photos, but I did not test that.
- enet is the only one that passes the sad and angry parts. It reads 70 sad faces and 46 angry faces right, against 38 and 8 today.
- enet does worse than today on happy and neutral faces. It reads 15 happy faces as disgust and 27 neutral faces as sad.
- Nothing broke. Every reader found a face in all 508 photos, and before the run each one read the repo's own happy and neutral test photos right.

### THE UNMET CRITERIA

- ferplus: sad needs a range above 38.4% and tops out at 2.9%. Angry's range starts at 9.8%, under 11.9%. Happy is 85.0%, under 87.1%.
- vit: sad's range tops out at 12.9%. Happy is 59.1%, under 87.1%.
- enet: happy is 75.6%, under 87.1%. Neutral is 70.9%, under 82.4%.

### THE EXPLICIT RESOLUTION PATH

1. Keep today's reader. Don't swap in any of these 3.
2. Don't tweak these 3 on these 508 photos. A setting picked after seeing these numbers would be tuned on the test.
3. Next try, on a new ticket: pick settings on a different open photo set. One idea is letting today's reader call happy and neutral and letting enet call sad and angry. Another is a looser face cut. Write a new PREREG, then test once on photos nobody has looked at yet.
4. Tired is still missing. None of the 3 readers has a tired feeling.

Not part of the bar, but worth knowing: on Belfy's 3 words, enet gets 75.0% of all 508 right, range 71.1% to 78.6%. Today's reader gets 64.2%, range 59.9% to 68.2%.

### Could these photos be in what they learned from?

- ferplus learned from FER2013, about 35,900 small gray web photos gathered in 2013, with the FER+ labels from 2016. The V_Expression photos were taken in 2018, so they can't be in it.
- vit learned from FER2013 too, says its card. It started from a general picture model that Google trained on ImageNet-21k, a photo set from 2011. So the V_Expression photos can't be in it either.
- enet learned from AffectNet, web photos published in 2017. Before that it practiced telling faces apart on VGGFace2, celebrity web photos published in 2018. The V_Expression photos stayed private until December 2025, so they are very unlikely to be in either set. The makers don't list every photo, so I can't fully rule it out.

### Files and how to run it

- Each reader's full tables are in `ferplus/report.txt`, `vit/report.txt` and `enet/report.txt`. Every photo's answer is in that reader's `results.json`.
- `enet/right_and_wrong.png` shows the first 3 right and first 3 wrong photos per face for the closest reader. It did not pass. The other 2 readers have the same picture in their folders.
- To run one: `python -I sim/runs/faces/faces.py sim/runs/faces/photos enet`, or `ferplus` or `vit` in place of `enet`. It downloads that reader's file into `sim/runs/faces/models/` and checks its fingerprint before it loads it.

## Round 2: her reader plus enet

PASS. I mixed her reader with enet and tested the mix once on 553 photos nobody here had looked at. It read 53 sad faces and 50 angry faces right, where her reader read 3 and 1. It is not wired into her brain, the robot or `hardware/`.

### The mixed reader

If enet's top feeling is sad or angry and its chance is 0.30 or more, the mixed reader says enet's feeling. If not, it says what her reader says. Both readers look at the same face.

### How I kept it honest

1. The V_Expression photos were seen in round 1, so no setting came from them.
2. I picked the setting on a new photo set, the TUNE set, by steps I wrote down in `PREREG.md` before I ran anything on it. It tried 40 settings and picked hand off at 0.30. All 40 are in `tune/report.txt`.
3. I froze that rule and the bar in `PREREG.md` and pushed it in commit f295a1a. Only then did I download the TEST photos.
4. Each reader ran once on the TEST photos. The first try stopped on a network timeout at photo 511 of 553, while it was still downloading and before any reader ran. The second try picked up there and finished.

| | TUNE set | TEST set |
|---|---|---|
| name | BDFE-6, the Bangladeshi Facial Expression Dataset | Emotion Detection Dataset |
| made by | Amir Sohel, Md Mizanur Rahman and Sarbajit Paul Bappy, Daffodil International University | Abu Raihan, Khwaja Yunus Ali University |
| license | CC BY 4.0 | CC BY 4.0 |
| people | 277 volunteers | 50 people |
| photos I used | 926: 152 angry, 276 happy, 221 sad, 277 neutral | 553: 153 angry, 107 happy, 151 sad, 142 neutral |
| kind | face photos, 512 by 512 pixels | full size phone photos in different light and places |

### What I found on the TEST set

| true face | her reader | mixed reader | a blind guess |
|---|---|---|---|
| happy | 106 of 107, 99.1% | 106 of 107, 99.1% | 14% |
| sad | 3 of 151, 2.0%, range 0.7% to 5.7% | 53 of 151, 35.1%, range 27.9% to 43.0% | 14% |
| angry | 1 of 153, 0.7%, range 0.1% to 3.6% | 50 of 153, 32.7%, range 25.8% to 40.5% | 14% |
| neutral | 85 of 142, 59.9% | 82 of 142, 57.7% | 14% |

- The sad ranges don't touch, and neither do the angry ranges. Happy stayed the same and neutral dropped 2.1 points, under the 5 point limit. All 4 parts of the bar hold.
- Her reader calls 129 of the 151 sad faces and 138 of the 153 angry faces neutral. On these phone photos it almost never says sad or angry.
- The mixed reader still calls most sad and angry faces neutral, 81 sad and 87 angry. It reads 56 of the 142 neutral faces as happy, the same mistake her reader makes.
- `test/report.txt` has both tables as printed, and `test/results.json` has every photo's chances.
- `test/right_and_wrong.png` shows the first 3 right and the first 3 wrong photos per face, picked by file name. Most of them show one man, because the file names follow the time each photo was taken.

### Not proven yet

- Her own camera in a real room. These are phone photos of people posing for the camera.
- Each person is in many photos. 553 photos come from 50 people, and photos of the same person look alike. The 95% ranges count each photo as separate, so the true ranges are wider. The gaps are big, 3 to 53 sad faces and 1 to 50 angry faces.
- Studio faces. On the 508 seen V_Expression photos the mix reads more sad faces, 59.8% against 29.9%, and more angry faces, 34.6% against 6.3%. But neutral falls from 87.4% to 68.5%, because the mix calls 28 plain faces sad. That run is not judged, and it would fail the neutral part. The tables are in `vexpr/report.txt`.
- Tired. Neither reader has a tired feeling.

### Run round 2 again

- `python -I sim/runs/faces/mix.py tune FOLDER` gets the TUNE zip, 42 MB, checks its fingerprint and writes `tune/`.
- `python -I sim/runs/faces/mix.py test FOLDER` gets the 553 TEST photos, about 600 MB, checks each fingerprint and writes `test/`. It stops if the photo list doesn't match `PREREG.md`.
- `python -I sim/runs/faces/mix.py vexpr FOLDER` writes `vexpr/`, which is not judged.

## Round 3: the film people

FAIL. 7 of the 8 faces are readable. Person b's sad face is not.

These are drawn people, not real ones. The plan and the bar went into `PREREG.md` and got pushed in commit 5ecf5d7 before any test picture was drawn. Then her own reader, `sim/eyes/eyes.py`, read 480 new pictures once. Nothing was changed after that.

| person | true face | she read it right | 95% range | readable? |
|---|---|---|---|---|
| a | happy | 47 of 48 | 89.1% to 99.6% | yes |
| a | sad | 34 of 48 | 56.8% to 81.8% | yes, just |
| a | plain | 45 of 48 | 83.2% to 97.9% | yes |
| a | surprised | 48 of 48 | 92.6% to 100.0% | yes |
| a | tired | she has no word for it | | no |
| b | happy | 48 of 48 | 92.6% to 100.0% | yes |
| b | sad | 27 of 48 | 42.3% to 69.3% | no |
| b | plain | 47 of 48 | 89.1% to 99.6% | yes |
| b | surprised | 48 of 48 | 92.6% to 100.0% | yes |
| b | tired | she has no word for it | | no |

Altogether she got 344 of 384 right. Always giving one answer gets 96.

What she says for each true face, both people together:

| true face | happy | sad | neutral | surprised |
|---|---|---|---|---|
| happy | 95 | 0 | 0 | 1 |
| sad | 0 | 61 | 35 | 0 |
| plain | 0 | 3 | 92 | 1 |
| surprised | 0 | 0 | 0 | 96 |
| tired | 0 | 5 | 91 | 0 |

She never said angry, disgust or fearful, and she found a face in every picture.

### THE ANATOMY OF THE FAILURE

- Every missed sad face was read as neutral, 35 of 96.
- Most misses come from faces turned 35 degrees away. There she read 3 of 24 sad faces right. Turned 5 degrees she read 22 of 24.
- Distance matters too. Person b's sad face was right 13 of 16 times at 0.9 m, 10 of 16 at 1.4 m and 4 of 16 at 1.85 m.
- Dim light made no clear difference: 173 of 192 right in dim light, 171 of 192 in bright light.
- I looked at these splits after the score, so they are clues and not proof.

### THE UNMET CRITERIA

- Person b, sad: the bottom of the range had to be above 50%. It is 42.3%. She needed 31 right and got 27.

### THE EXPLICIT RESOLUTION PATH

1. The film shows the answer from that very picture, right or wrong. If she says neutral to a sad face, the film says neutral.
2. For a sad moment, let her get close and in front of the person before she looks. That needs its own test on new pictures.
3. Don't reshape person b's sad face on these 480 pictures. They are seen now, so any new face needs new pictures.

### When she is not sure

Her reader can't say "not sure". It always picks one of 7 feelings when it finds a face.

| her top score | pictures | right |
|---|---|---|
| under 0.6 | 17 | 9 |
| 0.6 to 0.9 | 43 | 28 |
| 0.9 or more | 324 | 307 |

A low score is a warning, but a high score is no promise. 17 of the 35 missed sad faces scored 0.9 or more.

### What the film can't say

- Her brain gets 1 of 4 words: happy, sad, neutral or no face. Surprised goes in as neutral, all 96 times. So the film can say her reader saw surprised, but not that her brain knew it.
- Tired. She says neutral 91 of 96 times and sad 5 times.
- That she reads real people this well. On real photos in round 2, she got 3 of 151 sad faces right.

### Not proven yet

- The 48 pictures of each face are close cousins, 2 drawn people in 1 spot in 1 room. The true ranges are wider than the table says.
- Closer than 0.9 m, farther than 1.85 m, turned more than 35 degrees, and turned more than 20 degrees the other way.
- Faces while someone walks or while a face is changing.

### Run round 3 again

`python sim/blender/tests/face_table.py --out DIR --keep sim/runs/faces/film` takes about 8 minutes on the graphics card. Put the pictures in any DIR.
`film/report.md` has every table, `film/answers.json` has every picture's answer, and `film/right_and_wrong.png` shows up to 5 right and 5 wrong per face. Some faces had fewer than 5 wrong.

A different helper drew all 480 pictures again and scored them again. 479 answers were the same word. One happy face was a near tie and flipped, so their total was 343 of 384. Expect a repeat to move by about one picture.
`film/sad_read.png` and `film/sad_missed.png` are one sad face she read and one she missed. I picked those two.
Tests: `python -m pytest -q -c sim/blender/pytest.ini sim/blender/tests/test_face_table.py`.

## Run it again

First get the two model files once: `python sim/eyes/fetch.py`.
Then, from the repo folder: `python -I sim/runs/faces/faces.py sim/runs/faces/photos`.
It fetches the 508 photos, about 835 MB, into that folder and checks each one's fingerprint.
Then it writes `results.json`, `report.txt` and the picture. If the network drops, run it again and it picks up where it stopped.
Tests: `cd sim/runs/faces` and then `python -m pytest -q`.

## Credits

- Photos: V_Expression by Hoang-Anh Nguyen The, Ha Nguyen Dang and Chau Ma Thi, CC BY 4.0, https://doi.org/10.17632/9gr9cn3bbn.1. The picture cuts each photo down to the face and shrinks it.
- Face finder (YuNet, MIT license) and feeling model (MobileFaceNet, Apache 2.0) from OpenCV Zoo.
- ferplus: FER+ emotion model from the ONNX Model Zoo, MIT license, https://huggingface.co/onnxmodelzoo/emotion-ferplus-8.
- vit: vit-face-expression by trpakov, Apache 2.0, https://huggingface.co/trpakov/vit-face-expression.
- enet: enet_b2_7 from EmotiEffLib by Andrey Savchenko and team, Apache 2.0, https://github.com/sb-ai-lab/EmotiEffLib.
- TUNE photos: BDFE-6 by Amir Sohel, Md Mizanur Rahman and Sarbajit Paul Bappy, CC BY 4.0, https://doi.org/10.17632/fd62n6bdxr.1.
- TEST photos: Emotion Detection Dataset by Abu Raihan, CC BY 4.0, https://doi.org/10.17632/3n57hnbh4z.2. The picture cuts each photo down to the face and shrinks it.
