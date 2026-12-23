# What counts as a better face reader, written before I look

PREREG 2026-12-22: none of the 3 new readers below has seen any of the 508 photos yet. I only checked that each file loads and gives the right number of scores on random noise.

## The bar

Today's reader (`sim/eyes/eyes.py`, PR 201) on the 508 V_Expression photos:

| true face | accuracy | 95% range |
|---|---|---|
| happy | 92.1% | 86.1% to 95.7% |
| sad | 29.9% | 22.6% to 38.4% |
| angry | 6.3% | 3.2% to 11.9% |
| neutral | 87.4% | 80.5% to 92.1% |

A new reader passes only if all 4 hold:

1. Sad: the bottom of its 95% range is above 38.4%.
2. Angry: the bottom of its 95% range is above 11.9%.
3. Happy: 87.1% or more, so no more than 5 points under 92.1%.
4. Neutral: 82.4% or more, so no more than 5 points under 87.4%.

These are the raw reading table numbers: 1 of 7 feelings, a missed face counts as wrong, 95% ranges are Wilson ranges, the same as `faces.py` prints today.
If more than one passes, the winner is the one with the best accuracy on all 508. If none passes, the answer is FAIL.

## The 3 readers

| name | file | where from | fingerprint (sha256) | license | trained on |
|---|---|---|---|---|---|
| ferplus | emotion-ferplus-8.onnx | huggingface.co/onnxmodelzoo/emotion-ferplus-8 at 4d016bf | a2a2ba6a335a3b29c21acb6272f962bd3d47f84952aaffa03b60986e04efa61c | MIT on the card, Apache 2.0 on the tag, both open | FER2013 photos with the FER+ labels |
| vit | vit-face-expression.onnx, saved from onnx/model.onnx | huggingface.co/trpakov/vit-face-expression at ef0bc6f | e279a0eec58bba13c563598268768560c550c6e247676a2cb06bab644b39158a | Apache 2.0 | FER2013 |
| enet | enet_b2_7.onnx | github.com/sb-ai-lab/EmotiEffLib at 8de2d59 | 7863032d8c0c0bc259aa0dd7b8ebf6b607af454e7a0ea82be2b37767914ecd0f | Apache 2.0 | AffectNet, after face ID practice on VGGFace2 |

Each download matched the fingerprint its maker posts: the sha256 on Hugging Face, and the git fingerprint cdd6a6070b72ed2e59e15e810ae0ecdbcb0f7626 on GitHub for enet.

## How each one runs, fixed now

- Same 508 photos, same `faces.py`, same face finder, YuNet, with the same settings, same shrink to 640 pixels on the long side.
- Each reader cuts out the face box the finder gives, kept inside the photo, then follows its own model card:
  - ferplus: gray, 64 by 64 with an area resize because its card uses a smoothing resize, pixel values 0 to 255 as they are.
  - vit: color in RGB order, 224 by 224 with a bilinear resize, then (value / 255 - 0.5) / 0.5.
  - enet: color in RGB order, 260 by 260 with a bilinear resize, then value / 255, minus 0.485, 0.456, 0.406 and divided by 0.229, 0.224, 0.225.
- Each reader's feeling names map to Belfy's 7: anger to angry, fear to fearful, happiness to happy, sadness to sad, surprise to surprised. ferplus has an 8th feeling, contempt. Belfy has no contempt, so I leave it out, and every reader picks 1 of the same 7.
- One run per reader. No change to any setting after I see a number. faces.py prints Belfy's 3 word table too, but it is not part of the bar.

# Round 2: a combined reader, picked on one new photo set and tested once on another

PREREG 2026-12-22, written before I run any reader on either new photo set. The 508 V_Expression photos are seen now, so no rule or setting below comes from them.

## The two new photo sets

| use | set | license | people | photos I use |
|---|---|---|---|---|
| TUNE, picks the setting | BDFE-6 (Bangladeshi Facial Expression Dataset) by Amir Sohel, Md Mizanur Rahman and Sarbajit Paul Bappy, https://doi.org/10.17632/fd62n6bdxr.1 | CC BY 4.0 | 277 volunteers at Daffodil International University, with signed consent | the raw photos zip only, sha256 0d9c424361c137378a5fac10d065c7d9ef891026384902031588db4fb5a84231, its angry, happy, sad and normal folders: 152, 276, 221 and 277 photos, 926 in all. Normal means neutral. |
| TEST, judged once | Emotion Detection Dataset by Abu Raihan, Khwaja Yunus Ali University, https://doi.org/10.17632/3n57hnbh4z.2, version 2 | CC BY 4.0 | 50 people, phone camera photos in different light, poses and backgrounds | the original phone photos in the Anger, Happy, Neutral and Sad folders: .jpg and .jpeg only, no aug_ copies, no .heic photos OpenCV can't open, and a photo with the same sha256 as one before it is skipped. By the listing: 153 angry, 107 happy, 142 neutral, 151 sad, 553 in all. |

- Nobody has used either set here before. They come from 2 different universities, so the people differ.
- I have not downloaded the TEST photos. I read only the Mendeley listing, which gives each file's sha256. The code checks every photo against it and stops if the set is not at version 2.
- Neither reader can have learned from them. Today's reader is from July 2022. enet learned from AffectNet (2017) and VGGFace2 (2018). The TUNE photos went public in June 2026, the TEST photos were taken in 2025.

## The combined reader

Both readers look at the same face, the one today's face finder finds, cut and sized the same way as in round 1. Each one turns its 7 scores into 7 chances that add up to 1 (a softmax). Then 1 of 2 kinds of rule gives the answer:

- hand off at c: if enet's top feeling is sad or angry and its chance is c or more, the answer is enet's feeling. If not, the answer is today's reader's top feeling.
- mix w: take 1 minus w times today's chances plus w times enet's chances, and the answer is the top feeling.

The 40 settings I try, in this order: hand off at 0.95, 0.90, and so on down to 0.00, then mix 0.05, 0.10, and so on up to 1.00.

## How the TUNE set picks one setting

1. Today's reader on the TUNE photos is the base.
2. Keep only the settings where happy and neutral are each no more than 2 points under the base.
3. Of those, pick the one that lifts the weaker of sad and angry the most. A tie goes to the bigger sad plus angry lift, then to the first one in the order above.
4. If no setting is left after step 2, pick the one that loses the fewest happy and neutral photos, and a tie goes to the first one in the order above.

Scoring is the same as round 1: 1 of 7 feelings, and a missed face or a photo that won't open counts as wrong. The frozen rule and the TEST bar go below this line after the TUNE run and before the TEST run.

## Frozen after the TUNE run, before the TEST run

FROZEN 2026-12-22: hand off at 0.30.

In words: if enet's top feeling is sad or angry and its chance is 0.30 or more, the answer is enet's feeling. If not, the answer is what today's reader says.

The TUNE run picked it by the 4 steps above. Every setting's numbers are in `tune/report.txt`, and every photo's chances are in `tune/results.json`. On the 926 TUNE photos it lifts sad by 15.8 points and angry by 44.1 points over today's reader. Happy stays the same and neutral drops 1.8 points. Hand off at 0.25 down to 0.00 tie with it, and 0.30 comes first in the order. I have not downloaded a single TEST photo.

## The bar on the TEST set, fixed now

Scoring is the same as round 1: 1 of 7 feelings, a missed face or a photo that won't open counts as wrong, and the 95% ranges are Wilson ranges. The combined reader passes only if all 4 hold against today's reader on the same 553 TEST photos:

1. Sad: the bottom of the combined reader's 95% range is above the top of today's reader's 95% range.
2. Angry: the same as sad.
3. Happy: the combined reader is no more than 5 points under today's reader.
4. Neutral: the same as happy.

One run of each reader on the TEST photos, in one go of `mix.py test`. No change to the rule, the settings or the code after I see a number. PASS or FAIL is what it prints. Afterward `mix.py vexpr` prints both readers on the 508 V_Expression photos too, but those photos are seen, so that is not judged.

# Round 3: can she read the film people?

PREREG 2026-12-23, written before I draw or read any picture below. John's film may only say what her reader really answered, so this test finds out which of the made up faces she can read.

## What is frozen

- Her reader is `sim/eyes/eyes.py` as it is, the one from PR 201 and the "her reader" side of PR 205. The mix with enet is not wired into her, so it is not used.
- The faces are the ones from commit e9e6aa2: happy, sad, plain, surprised and tired, on person a and person b. No face, light, room or reader setting changes after I see a number.

| file | first 12 of its sha256 |
|---|---|
| sim/eyes/eyes.py | 39179b17c00d |
| face_detection_yunet_2023mar.onnx | 8f2383e4dd3c |
| facial_expression_recognition_mobilefacenet_2022july.onnx | 4f61307602fc |
| person_a.glb | 86cabb2ef651 |
| person_a_sit.glb | dbdaf87d15e7 |
| person_b.glb | fb30f7c47cca |
| person_b_sit.glb | e8f1324c7e2c |

## What was already looked at

- Shaping the faces used person a only, standing, in apartment site85, in full light, at 3 spots: 0.8 m straight on, 1.3 m turned 15 degrees and 1.0 m turned 30 degrees. All 5 shaping rounds used those same 3 spots.
- The test planned in commit e9e6aa2 was person b in site85 at 0.6, 1.0, 1.5 and 2.0 m, turned 0, 10, 25 and 40 degrees. It stopped after 57 of 160 pictures. It only reads faces once every picture is drawn, so it gave no answers. This round replaces it and uses none of its distances or turns.
- Another helper's first film days read person b's sad face a few times, and the answers I saw were neutral or no face. Nothing was changed because of them. So I already expect sad to be hard.
- To check the camera aim, I drew 4 pictures of person b from behind, with the reader switched off. No face showed.

## The pictures

480 pictures, every mix of these, in apartment site210, where no face was ever shaped or tested:

| what | choices |
|---|---|
| person | a, b |
| true face | happy, sad, plain, surprised, tired |
| pose | standing, sitting |
| distance from her camera | 0.9, 1.4, 1.85 m |
| turned away | 35, 20 and 5 degrees one way, 20 degrees the other way |
| light | the film's own light, and 3 tenths of it |

That is 48 pictures for each face on each person. The size, lens and camera height are the ones in `her_eyes.py`. A sitting person has no chair under them here.

## How it is judged

- Right means her reader's top feeling of 7 is the true face. Plain counts as neutral. A missed face counts as wrong.
- Tired is never judged, because she has no word for it. I only write down what she says.
- The 95% ranges are Wilson ranges from `faces.py`. These pictures are close cousins of each other, not 48 different people, so the true ranges are wider.

## The bar

A face on a person is readable when the bottom of its 95% range is above 50%, so she is right more often than not. With 48 pictures that means 31 or more right. The round is a PASS only if all 8 are readable: happy, sad, plain and surprised, on both person a and person b.

Whatever comes out, the film's words follow the reader's answer in that very picture, right or wrong. A face that misses the bar is called not readable, by name.

## What I report

Every face, the full mix-up table for both people together and each alone, the split by pose, distance, turn and light, and the one word her brain gets (happy, sad, neutral or no face). Her reader has no "not sure" answer, so I also count how often she is right when her top score is low, middle and high.

One run: `python sim/blender/tests/face_table.py --out DIR --keep sim/runs/faces/film`. If the drawing crashes before it reads any face, I may start it again unchanged and I will say so.
