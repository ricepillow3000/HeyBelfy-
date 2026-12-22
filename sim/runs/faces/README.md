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

## Run it again

First get the two model files once: `python sim/eyes/fetch.py`.
Then, from the repo folder: `python -I sim/runs/faces/faces.py sim/runs/faces/photos`.
It fetches the 508 photos, about 835 MB, into that folder and checks each one's fingerprint.
Then it writes `results.json`, `report.txt` and the picture. If the network drops, run it again and it picks up where it stopped.
Tests: `cd sim/runs/faces` and then `python -m pytest -q`.

## Credits

- Photos: V_Expression by Hoang-Anh Nguyen The, Ha Nguyen Dang and Chau Ma Thi, CC BY 4.0, https://doi.org/10.17632/9gr9cn3bbn.1. The picture cuts each photo down to the face and shrinks it.
- Face finder (YuNet, MIT license) and feeling model (MobileFaceNet, Apache 2.0) from OpenCV Zoo.
