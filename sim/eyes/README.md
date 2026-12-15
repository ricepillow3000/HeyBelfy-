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

The face finder only counts a face when it is at least 0.85 sure (`FACE_CUTOFF`). It was 0.90 before HB-133, and a head turned all the way
to the side scores about 0.86 to 0.90, so those faces were thrown away and Belfy said `gone`. The new cutoff is the biggest step of 0.05 that is not above the
lowest best-face score of the side and three quarter photos of the same first 51 people (lowest 0.857). Nothing from the other 51 people or the rooms helped pick it.

Real run on John's desktop PC, 14 Dec 2026, `python accuracy.py`, after HB-133 (before HB-133: side 131 of 204, looking_away 335 of 408):

| true doing | photos | right | accuracy |
|---|---|---|---|
| facing | 102 | 102 | 100.0% |
| looking_away | 408 | 408 | 100.0% |
| three_quarter | 204 | 204 | 100.0% |
| side | 204 | 204 | 100.0% |
| gone | 25 | 25 | 100.0% |

Confusion (rows true, columns given):

| true \ given | facing | looking_away | gone |
|---|---|---|---|
| facing | 102 | 0 | 0 |
| looking_away | 0 | 408 | 0 |
| gone | 0 | 0 | 25 |

Side photos with no face found: 0 of 204. Before HB-133: 73 of 204 (side 131 of 204, looking_away 335 of 408).

### Turned heads (HB-136)

On a profile all 5 face points sit on one side, so the feeling model sees a zoomed eye and cheek and often says "sad".
Now when the head is turned `FEEL_LIMIT` (0.7 eye gaps of nose offset, the same turn number as above) or more, Belfy says "neutral", which means "I can't tell".
`FEEL_LIMIT` was picked by `accuracy.py` on the 51 calibration people only (510 photos with a face): it tries 0.1 to 2.0 in steps of 0.1 and keeps the one with the most right answers, a tie goes to the smaller. The held-out people were never used.

On calibration 0.7 and 0.8 tied (369 right each of 510), and the tie rule picks the smaller.

Held-out people only (51 of 102), real run, accuracy per true angle, before (no limit) and after:

| true angle | photos | before | after |
|---|---|---|---|
| front | 102 | 91.2% | 91.2% |
| three quarter | 204 | 88.2% | 85.3% |
| side | 204 | 36.8% | 50.0% |

After, a side photo is always "neutral": all 102 neutral side photos are right and all 102 smiling ones are wrong (before, 83 of 204 side photos read "sad", now 0).
A few three quarter photos still read sad: 2 of 204 held-out photos. Smiling three quarter photos read neutral more often (24 of 102, was 16).
The London Set has no sad photos, so how often a really sad person on a turned head now gets "neutral" is UNMEASURED.
"Neutral" on a turned head is an honest "I can't tell", not a claim that the person feels nothing.

Where it is weak, plainly:

- The 25 Poly Haven rooms are only clean, empty rooms (best face score on any of them 0.297, far under 0.85), so false alarms in
  a messy home with posters, shelves or clothes on a chair are UNMEASURED.
- The side face has only 5 points (the eyes, nose and mouth corners are guessed), so how a person feels on a side face is not checked.
- Facing was only tested on straight studio photos, so 100% there says little about a real room.
- The limit is one number for everyone. A person looking down or up is not measured at all.
- The margin is thin: some held-out people facing the camera turned 0.15, close to the 0.17 limit.
- How a person feels was never tested on turned heads. In a check, a calm turned face came out happy.
- Waving is never said yet.

## Live

Belfy can watch a camera or a folder of photos and say one line, like `happy facing 20 1.25`, when what she sees changes.

- Camera: `python live.py` (or `python live.py --camera 1` for another camera).
- Folder: `python live.py --folder photos --fps 10` reads the .jpg and .png files in name order, as if they came 10 a second.

The line is the feeling, what the person is doing, the bearing and the meters, with one space between. It prints a new line only when
something in it changes, so another program can read it.
Belfy keeps about 1 second of answers for each word and goes with the one that shows up most. This stops one blurry
frame from making the line flicker. Other messages go to the side, so they never mix with the lines.

When the camera is on, its light shows. Press Ctrl+C to stop and the camera turns off.
It saves nothing: no photos, no video, no files, and nothing goes over the internet.

## Check with a real camera (John)

This measures what is not proven yet: how far off the distance and the direction are, and whether Belfy sees fake faces in a messy room.
No picture is saved and nothing leaves your PC. You can stop any time with Ctrl+C.

1. Do this on your laptop, because the desktop PC has no camera.
2. On the laptop, get the newest HeyBelfy code: open the HeyBelfy folder and run `git pull` (or copy the folder over from the desktop).
3. Get a tape measure and painter's tape.
4. Put the laptop so the camera is at face height and points straight out.
5. Measure 1 meter straight out from the camera lens and put a tape mark there.
6. Do the same at 2 meters and at 3 meters.
7. At the 2 meter mark, put one more mark half a meter to the left of it and one half a meter to the right of it.
8. In the `sim/eyes` folder, run `python check.py` (add `--camera 1` for another camera).
9. Read the step on the screen. Left and right mean your own left and right as you face the camera.
10. Press Enter. A countdown from 10 starts, so walk to that mark before it ends. Need more time? Run with `--wait 20`.
11. Stand still, facing the camera, until the screen says "got it".
12. Do the same for each step. For the last step, press Enter, leave the room before the countdown ends, and wait outside and count to 20. Then come back.
13. Copy the table that prints at the end and send it.

The direction numbers also include the difference between your webcam's view angle and the ESP32 camera's 55.35 degrees.

### Check the faces (laptop only)

This asks if Belfy reads your happy, sad and plain faces right. Nothing is saved and nothing leaves your PC.

1. Stay at your laptop, with the tape marks at 1 meter and 2 meters from before.
2. In the `sim/eyes` folder, run `python check.py --feelings`.
3. Read the step on the screen.
4. Press Enter.
5. Walk to the mark it names (1 meter first, later 2 meters) before the countdown ends.
6. Make the face it asks for.
7. Hold still until it says got it.
8. Walk back to the laptop.
9. Do steps 3 to 8 again until all 6 faces are done (happy, sad, plain at 1 meter, then the same at 2 meters).
10. Copy the table that prints at the end and send it.

How to read the table: each row is the face you were asked to make.
"Read right" is how many of the pictures Belfy got right, like 25/30.
The next four columns count what Belfy said for that row: happy, sad, neutral, or no_face (it could not find a face).
If a sad row has a big number under neutral, Belfy mixes up a sad face with a plain one. A big number under happy is a different mix-up.
It is one person making acted faces and nothing was tuned, so it is a check, not a score.

## For Belfy's brain

The line is `<feeling> <doing> <bearing> <meters>`, for example `happy facing 20 1.25`.
The feeling is `happy`, `sad`, `neutral` or `no_face`.
The doing is `facing`, `looking_away`, `waving` or `gone`.

`Eyes().sense(image)` gives `(feeling, doing, sin, cos, meters)` from one look. `see()` still gives the first two.

`eyes.slots(label, doing)` turns the pair into 8 numbers, 1.0 for the word and 0.0 for the rest, in this order:
happy, sad, neutral, no_face, then facing, looking_away, waving, gone. Pod 8 decides where they sit in the brain's senses.

- All 8 zeros means no label yet (`slots(None, None)`). A `None` half gives zeros for that half.
- A word that is not in the lists raises a `ValueError`.
- The waving number is always 0 for now, because Belfy cannot see waving yet.
- Each word changes once it wins more than half of the last second of answers. The two words change on their own,
  so two lines can come close together, and for a moment the halves can disagree, like `no_face facing`.
- How a person feels is only read well on faces turned toward the camera. A smiling face seen from the side
  came out `sad` in a check, so the brain should trust the feeling most when the doing is `facing`.
- Everything stays on this PC. Nothing is saved and nothing goes over the internet.

### Where the person is

The two numbers at the end of the line come from the same face as the two words. Their order for the brain is
bearing as sin then cos, then distance in meters.

- Bearing: the angle to the person, in degrees on the line (whole degrees, nearest 10). 0 is straight ahead, a
  positive number means the person is to Belfy's left, same as the brain's goal direction, and a negative number
  to her right. This assumes the camera picture is not mirrored.
  `sense()` gives it as sin and cos of that angle.
- Meters: how far away the person is, to the nearest 0.25, always with 2 decimals.
- Both are the middle value of the faces seen in the last second, so one wild frame does not move them.
- When the person is gone, the line says `0 0.00` and `sense()` gives 0.0 for sin, cos and meters.

How it works: the face box tells where the face sits across the picture (bearing) and how tall it is (distance,
using the height so a turned head still works). The numbers behind it:

- Camera view: 55.35 degrees across the picture. The Espressif ESP32-S3-EYE guide
  (https://documentation.espressif.com/esp-who/master/docs/en/get-started/ESP32-S3-EYE_Getting_Started_Guide.md)
  says its OV2640 camera has a 66.5 degree field of view. Belfy takes that as the corner to corner angle, and a 4:3 picture is
  2 x atan(tan(33.25 degrees) x 0.8) = 55.35 degrees across. A test checks that sum.
- Eye gap: 0.063 meters, the average adult (Dodgson 2004, Proc. SPIE 5291).
- Face height is 2.93 eye gaps. Belfy picked this by `python accuracy.py`: the middle value over the facing London set photos of the
  lower half of the people by id (51 people). The run below is on the upper half only, which never helped pick it.
- John's webcam has its own view angle, so its bearing is off by the ratio of the two angles until we measure it.

Real run on John's desktop PC, 14 Dec 2026, `python accuracy.py`, on the upper half (51 held-out people). "The other 51 people" in its first line means the lower half:

```
FACE_PER_EYE_GAP picked on the other 51 people: 2.9340. eyes.py uses: 2.93

Front distance over 51 people, in meters: median 0.388, spread (p90 - p10) / median 12.9%
Three-quarter distance / front distance, median over 51 people: 1.019
absolute distance and bearing error: UNCONFIRMED (no photo set with known distances or angles)
```

What that says, plainly:

- The spread is 12.9%: different people at the same kind of studio spot gave distances that vary that much. That is how
  steady it is, not how right it is.
- Turning the head to three quarters changed the distance by only 1.9%, so a turned head does not fool it much.
- The absolute error is UNCONFIRMED. We have no photo set with known distances or angles, and the London photos came
  from an unknown camera, so the 0.388 meters is not a real distance.
- Bearing was only checked by moving a photo left and right in a test, not against real angles.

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

### Turned sad faces (CMU Face Images)

Real run on John's desktop PC, 14 Dec 2026: `python cmu.py FOLDER`, on the full size
photos of the CMU Face Images set (the `.bad` files and the smaller `_2` and `_4` copies are skipped).
This is a held-out measure: nothing was tuned on these photos and no setting was changed.
Nothing is saved and nothing is sent anywhere. The photos are 128x120 grey, unlike the ESP32
color frames. They are not resized: the finder only shrinks a picture whose longest side is over 640,
so it sees them at 128x120 as they are. The photos with sunglasses are included.

Photos where the true face is sad:

| pose | happy | sad | neutral | no_face |
|---|---|---|---|---|
| straight | 5 | 3 | 31 | 0 |
| left | 0 | 0 | 22 | 18 |
| right | 1 | 0 | 12 | 25 |
| up | 3 | 1 | 7 | 28 |

Photos where the true face is happy:

| pose | happy | sad | neutral | no_face |
|---|---|---|---|---|
| straight | 29 | 0 | 8 | 2 |
| left | 11 | 0 | 16 | 13 |
| right | 7 | 2 | 11 | 18 |
| up | 13 | 0 | 2 | 23 |

Photos where the true face is neutral:

| pose | happy | sad | neutral | no_face |
|---|---|---|---|---|
| straight | 2 | 0 | 38 | 0 |
| left | 0 | 0 | 25 | 14 |
| right | 1 | 0 | 16 | 23 |
| up | 5 | 1 | 10 | 23 |

Photos where the true face is angry:

| pose | happy | sad | neutral | no_face |
|---|---|---|---|---|
| straight | 12 | 3 | 21 | 2 |
| left | 1 | 1 | 20 | 16 |
| right | 2 | 2 | 9 | 26 |
| up | 3 | 0 | 8 | 29 |

Sad came out neutral because of the turn limit: straight 0, left 1, right 1, up 0.
Turned sad faces read as happy: 4.

Plainly: on these photos Belfy mostly says neutral for a sad face, even straight on (3 of 39 read as sad), and often finds
no face at all when the head is turned. The turn limit is not the main reason sad turns neutral.

### Control: are small grey photos the problem?

Real run on John's desktop PC, 14 Dec 2026: `python control.py CMU_FOLDER`. Measurement only: nothing in `eyes.py` was changed or tuned.
I took the 102 London front photos from the half of the people we never used to pick any setting (neutral_front and smiling_front).
I made them look like CMU's photos: black and white, still stored with the 3 usual color layers, then shrunk smoothly.
The shrink makes the face box as tall as on CMU's straight photos.
The face finder measured both medians: 52.4 pixels on 152 full size CMU straight photos (the `.bad` files and the `_2` and `_4` copies are skipped),
and 290.3 pixels on the 102 London photos at the size the Eyes sees them (longest side 640). The scale is 52.4 / 290.3 = 0.180.
The CMU photos are only read, never copied into the repo. The London photos come from the same cached files as `accuracy.py`.

| photos | happy read as happy | neutral read as neutral | face found |
|---|---|---|---|
| full-size | 45/51 (88.2%) | 48/51 (94.1%) | 102/102 (100.0%) |
| CMU-like | 41/51 (80.4%) | 49/51 (96.1%) | 102/102 (100.0%) |

The full-size row matches the 91.2% front feeling number above (93 of 102).
Plainly: happy stayed close to its full-size number (88.2% to 80.4%, 4 photos fewer) and neutral did not drop, so small grey photos are not the main reason sad reads so badly on CMU (3 of 39). So the likely reason is sad itself: it looks like the model's weak spot.
The London Set has no sad photos, so how well sad reads at full size is still unmeasured. This control only shows that tiny grey photos are fine for happy and neutral.

### Find a person when no face shows (HB-176)

Two body finders, measured side by side so Belfy can find a person whose face is hidden (back turned, far away, side on).
This only measures and picks. It does not change what Eyes says.

Run it: `python fetch.py` (grabs both models), then `python body.py <data folder>`.
`python openimages.py DATA_DIR` builds the data folder (it downloads the Open Images csv files and the 800 photos, then writes `people2.csv`). The folder holds `people2.csv` (each row is a "person" to find or an "ignore" region that is never a false find) and an `images` folder. Add `--gallery FOLDER` to save 6 blurred example photos with the boxes drawn on them. Without it nothing is written to disk.

A person is "face-hidden" when the face finder sees no face inside their box. A finder "finds" a person when its box center is inside the person's box and the person's center is inside its box. A finder box that finds nobody is a false find.
Each finder's cutoff was picked on the lower half of the photos only (best face-hidden recall with at most 0.10 false finds per photo), then scored once on the upper half.
The face finder is the same YuNet that Eyes uses.
The MediaPipe finder gives a face box of its own, so I use its hip and body circle points instead: the box is centered on the hip middle and reaches as far as the circle point.

| finder | cutoff | face-hidden people found | all people found | false finds per photo | median ms | photos | people | face-hidden |
|---|---|---|---|---|---|---|---|---|
| NanoDet | 0.45 | 283/532 (53.2%) | 538/835 (64.4%) | 0.06 | 32.5 | 383 | 835 | 532 |
| MediaPipe | 0.55 | 123/532 (23.1%) | 312/835 (37.4%) | 0.10 | 23.2 | 383 | 835 | 532 |

Open Images V5 validation, CC BY 2.0 photos, split by photographer: cutoff picked on the lower half, scored on the upper half.

The first run counted only boxes labeled Person; Open Images also labels people as Man, Woman, Boy or Girl, so I fixed the labels using the tuning half only and scored the other half again.
The MediaPipe boxes were clipped to the picture after review, and both halves were re-run.

The ms numbers depend on how busy the PC is. Three runs on the same photos gave NanoDet 32.5, 86.7 and 148.8 ms and MediaPipe 23.2, 69.3 and 100.4 ms, so MediaPipe was faster each time, but treat one run's ms as rough.

Pick: NanoDet. On the scored half it finds 283 of 532 face-hidden people against 123 for MediaPipe, with 0.06 false finds per photo against 0.10.

Will it fit the robot? Not measured on the chip yet. NanoDet is 3.8 MB as float, and OpenCV Zoo also has a smaller int8 version. Pod 13's notes list 520 KB of chip RAM plus 4 to 8 MB of PSRAM (not yet checked on John's board), and Espressif's ESP-DL tool can turn an ONNX model into int8. How fast it runs there stays unknown until it is tried on the board.

## Credits

- YuNet face finder, OpenCV Zoo, MIT license.
- Facial expression model (MobileFaceNet), OpenCV Zoo, Apache 2.0 license.
- Test photos of faces: Face Research Lab London Set by Lisa DeBruine and Benedict Jones,
  CC BY 4.0, https://doi.org/10.6084/m9.figshare.5047666 (neutral_front and smiling_front, plus the
  neutral and smiling left and right 3quarter and profile zips for the looking away test).
  Changes made: resized. `tests/happy.jpg` is `smiling_front/172_08.jpg` (picked by eye as a clear smile) and
  `tests/neutral.jpg` is `neutral_front/002_03.jpg`, both resized. `tests/away.jpg` is `neutral_right_3quarter/002_04.jpg`, longest side 480, JPEG 85.
  `tests/side.jpg` is `neutral_left_profile/038_01.jpg` (a person from the first 51), longest side 480, JPEG 85.
  `tests/side_smile.jpg` is `smiling_left_profile/102_06.jpg` (a held-out person, never used to pick a number), longest side 480, JPEG 85.
- Test photos with no face: indoor pictures from Poly Haven, CC0. `tests/room.jpg` is `photo_studio_01`, longest side 480, JPEG 85.
- Optional sad test (`python accuracy.py --vexpr DIR`): V_Expression dataset by Hoang-Anh Nguyen The,
  Ha Nguyen Dang and Chau Ma Thi, CC BY 4.0, https://data.mendeley.com/datasets/9gr9cn3bbn/1.
  Download the photos by hand and point `--vexpr` at the folder. Nothing from it is stored in this repo.
- Turned sad faces test (`python cmu.py FOLDER`): Mitchell, T. (1997). CMU Face Images [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5JC79
  CC BY 4.0. Download the photos by hand and point `cmu.py` at the `faces` folder. Nothing from it is stored in this repo.
- Body finders (`python body.py DATA`): NanoDet and MediaPipe person detection, OpenCV Zoo, Apache 2.0.
  Pinned commits: [NanoDet](https://github.com/opencv/opencv_zoo/tree/510899a2a0adb8c25957915fd030d66dbd553919/models/object_detection_nanodet),
  [MediaPipe person detection](https://github.com/opencv/opencv_zoo/tree/8e2b658d1007864a24cc2cf0e5b4288c74b32584/models/person_detection_mediapipe).
  Their licenses are in the `licenses/` folder.
- Open Images V5 (Kuznetsova et al. 2020), boxes CC BY 4.0, photos CC BY 2.0; the photos stay outside the repo.
