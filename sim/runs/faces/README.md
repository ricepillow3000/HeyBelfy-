# Can Belfy read a face?

Partly. She reads happy and neutral faces well. She misses most sad faces and almost every angry face. She can't say tired at all.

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
