# Belfy's eyes

Belfy looks at one photo and says one word: `no_face`, `happy`, `sad` or `neutral`.
It all happens on this computer. Nothing goes over the internet.

## How to run

1. `pip install -r requirements.txt`
2. `python fetch.py` (gets the two small model files once, into `models/`)
3. Label a photo:

```python
import cv2
from eyes import Eyes

print(Eyes().label(cv2.imread("me.jpg")))
```

4. Check how well it works: `python accuracy.py` (downloads the test photos into `testset/`)
5. Run the tests: `python -m pytest -q`. The photo tests get the model files first if they are missing (the same as `python fetch.py`). The online checks do not run them yet.

## How it works

1. A face finder (YuNet) looks for faces. With no face, the answer is `no_face`.
2. With many faces, Belfy uses the biggest one.
3. A feeling reader (MobileFaceNet) picks one of 7 feelings.
4. The 7 feelings become 4 words: happy is happy, neutral is neutral, sad is sad.
   Angry, disgust and fearful become sad. Surprised becomes neutral.

## Live

Belfy can watch a camera or a folder of photos and say one word when the steady feeling changes.

- Camera: `python live.py` (or `python live.py --camera 1` for another camera).
- Folder: `python live.py --folder photos --fps 10` reads the .jpg and .png files in name order, as if they came 10 a second.

It prints one word per line, only when the feeling changes, so another program can read it.
Belfy keeps about 1 second of answers and goes with the one that shows up most. This stops one blurry
frame from making the word flicker. Other messages go to the side, so they never mix with the words.

When the camera is on, its light shows. Press Ctrl+C to stop and the camera turns off.
It saves nothing: no photos, no video, no files, and nothing goes over the internet.

## Privacy

The reading code never saves a photo, never opens a network connection and
remembers nothing between photos. A test blocks saving files and network
connections while Belfy reads a photo, and Belfy must still give its answer. Another test
checks that the reading file only imports `pathlib`, `cv2` and `numpy`.

## How well it works

Real run on John's desktop PC, 14 Dec 2026, `python accuracy.py`:

| true label | photos | right | accuracy |
|---|---|---|---|
| no_face | 25 | 25 | 100.0% |
| happy | 102 | 90 | 88.2% |
| neutral | 102 | 97 | 95.1% |
| sad | not measured | | |
| overall | 229 | 212 | 92.6% |

Mixups: 12 smiling photos were read as neutral, 5 neutral photos as happy. Nothing was read as sad.
Speed: 48 to 82 ms per photo on this PC (runs printed 81.7, 54.4, 48.4 and 50.7), so 12 to 20 photos a second.

Where it is weak, plainly:

- Sad is not tested yet. We found no free sad photo set a script can download. The
  20 photos of John that he takes later or the V_Expression photos (`--vexpr`) will fill this in.
- Some "smiling" photos in the London set are soft, closed mouth smiles. Those often come out neutral.
- These are studio photos: straight on, even light, plain wall. A webcam in a dim room, a tilted
  head or glasses will do worse. We have not measured that.
- The no face photos are empty rooms. Pets, posters or a TV with faces on it were not tested.
- Angry, disgust and fearful turn into sad, and surprised turns into neutral. That rule was set
  before any test and has not been checked on real angry or scared faces.
- Nothing was tuned on these photos. The models are used exactly as their makers shipped them.

## Credits

- YuNet face finder, OpenCV Zoo, MIT license.
- Facial expression model (MobileFaceNet), OpenCV Zoo, Apache 2.0 license.
- Test photos of faces: Face Research Lab London Set by Lisa DeBruine and Benedict Jones,
  CC BY 4.0, https://doi.org/10.6084/m9.figshare.5047666 (neutral_front and smiling_front).
  Changes made: resized. `tests/happy.jpg` is `smiling_front/172_08.jpg` (picked by eye as a clear smile) and
  `tests/neutral.jpg` is `neutral_front/002_03.jpg`, both resized.
- Test photos with no face: indoor pictures from Poly Haven, CC0.
- Optional sad test (`python accuracy.py --vexpr DIR`): V_Expression dataset by Hoang-Anh Nguyen The,
  Ha Nguyen Dang and Chau Ma Thi, CC BY 4.0, https://data.mendeley.com/datasets/9gr9cn3bbn/1.
  Download the photos by hand and point `--vexpr` at the folder. Nothing from it is stored in this repo.
