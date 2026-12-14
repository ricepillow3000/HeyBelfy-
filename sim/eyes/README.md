# Belfy's eyes

Belfy looks at one photo and says how the person feels (`no_face`, `happy`, `sad` or `neutral`)
and what they are doing (`facing`, `looking_away` or `gone`).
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

## What you are doing

Belfy can also say what the person is doing, with `Eyes().see(image)`. It gives a pair, like `("happy", "facing")`.

- `facing`: the face points at the camera.
- `looking_away`: the head is turned to the side.
- `gone`: no face found.
- `waving`: not given yet. Waving needs a model that sees arms and hands, and we do not have one. The word is saved in the list so other parts of Belfy can already use it later.

How it decides: the face finder gives the two eyes and the nose. Belfy measures how far the nose sits from the middle of the eyes,
in eye gaps. More than 0.17 means `looking_away`. Less means `facing`. No face means `gone`.

The limit was picked (0.167, rounded to 0.17) by `python accuracy.py` on the first 51 of 102 people in the London set (by their number). The report
below uses only the other 51 people, who were never used for picking. The 25 empty rooms were never used for picking either.

Real run on John's desktop PC, 14 Dec 2026, `python accuracy.py`:

| true doing | photos | right | accuracy |
|---|---|---|---|
| facing | 102 | 102 | 100.0% |
| looking_away | 408 | 335 | 82.1% |
| three_quarter | 204 | 204 | 100.0% |
| side | 204 | 131 | 64.2% |
| gone | 25 | 25 | 100.0% |

Confusion (rows true, columns given):

| true \ given | facing | looking_away | gone |
|---|---|---|---|
| facing | 102 | 0 | 0 |
| looking_away | 0 | 335 | 73 |
| gone | 0 | 0 | 25 |

Side photos with no face found: 73 of 204.

Where it is weak, plainly:

- A head turned all the way to the side often has no face found. Belfy then says `gone`, which is wrong: 73 of the 204 side photos.
- Facing was only tested on straight studio photos, so 100% there says little about a real room.
- The limit is one number for everyone. A person looking down or up is not measured at all.
- The margin is thin: some held-out people facing the camera turned 0.15, close to the 0.17 limit.
- How a person feels was never tested on turned heads. In a check, a calm turned face came out happy.
- Waving is never said yet.

## Live

Belfy can watch a camera or a folder of photos and say one line, like `happy facing`, when what she sees changes.

- Camera: `python live.py` (or `python live.py --camera 1` for another camera).
- Folder: `python live.py --folder photos --fps 10` reads the .jpg and .png files in name order, as if they came 10 a second.

The line is two words with one space: the feeling, then what the person is doing. It prints a new line only when
either word changes, so another program can read it.
Belfy keeps about 1 second of answers for each word and goes with the one that shows up most. This stops one blurry
frame from making the line flicker. Other messages go to the side, so they never mix with the lines.

When the camera is on, its light shows. Press Ctrl+C to stop and the camera turns off.
It saves nothing: no photos, no video, no files, and nothing goes over the internet.

## For Belfy's brain

The line is `<feeling> <doing>`, for example `sad gone`. The feeling is `happy`, `sad`, `neutral` or `no_face`.
The doing is `facing`, `looking_away`, `waving` or `gone`.

`eyes.slots(label, doing)` turns the pair into 8 numbers, 1.0 for the word and 0.0 for the rest.
They fill the brain's senses slots 17 to 24, in this order:

| slots | word |
|---|---|
| 17 | happy |
| 18 | sad |
| 19 | neutral |
| 20 | no_face |
| 21 | facing |
| 22 | looking_away |
| 23 | waving |
| 24 | gone |

- All 8 zeros means no label yet (`slots(None, None)`). A `None` half gives zeros for that half.
- A word that is not in the lists raises a `ValueError`.
- Slot 23 (waving) is always 0 for now, because Belfy cannot see waving yet.
- Each word changes once it wins more than half of the last second of answers. The two words change on their own,
  so two lines can come close together, and for a moment the halves can disagree, like `no_face facing`.
- How a person feels is only read well on faces turned toward the camera. A smiling face seen from the side
  came out `sad` in a check, so the brain should trust the feeling most when the doing is `facing`.
- Everything stays on this PC. Nothing is saved and nothing goes over the internet.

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
  CC BY 4.0, https://doi.org/10.6084/m9.figshare.5047666 (neutral_front and smiling_front, plus the
  neutral and smiling left and right 3quarter and profile zips for the looking away test).
  Changes made: resized. `tests/happy.jpg` is `smiling_front/172_08.jpg` (picked by eye as a clear smile) and
  `tests/neutral.jpg` is `neutral_front/002_03.jpg`, both resized. `tests/away.jpg` is `neutral_right_3quarter/002_04.jpg`, longest side 480, JPEG 85.
- Test photos with no face: indoor pictures from Poly Haven, CC0.
- Optional sad test (`python accuracy.py --vexpr DIR`): V_Expression dataset by Hoang-Anh Nguyen The,
  Ha Nguyen Dang and Chau Ma Thi, CC BY 4.0, https://data.mendeley.com/datasets/9gr9cn3bbn/1.
  Download the photos by hand and point `--vexpr` at the folder. Nothing from it is stored in this repo.
