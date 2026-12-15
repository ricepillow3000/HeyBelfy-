# Belfy's brain on a chip

Belfy's trained brain, as plain C that a small robot chip (ESP32 class) can run. No malloc, no libraries beyond `tanhf` from the C math header.

- `export.py` turns a trained SB3 brain (zip) into `belfy_weights.h`: float32 weights, plus int8 weights with one scale per output neuron.
- `belfy_brain.c` and `belfy_brain.h`: `belfy_pick(obs, scores)` gives her move (0 to 4: idle, forward, back, left, right). C++ (an Arduino sketch) can include it too.
- Build with `-DBELFY_INT8` to use the int8 weights (about 4 times less flash).
- She picks the move with the biggest score. SB3 picks the biggest chance after softmax, which is the same move unless the top two scores are closer than about 0.0000001.

Make a header, from this folder (the zip is wherever `train.py` saved it):

```
python export.py ../models/gentle_flying_seed0.zip belfy_weights.h
```

`belfy_weights.h` is made, not written by hand, so git ignores it.

## The check

The test builds the C brain with zig as WebAssembly and runs it in Node, so Windows Smart App Control never has to trust a new program. It needs the C compiler once:

```
python -m pip install ziglang==0.17.1
```

Then, from this folder: `python -m pytest -q -s`. It records 2,000 looks from validation rooms (seeds 2000 to 2199) with a small test brain (2,048 steps of training) and checks that the float C brain picks the same move as SB3 every time. It prints how often the int8 brain agrees. CI does not run this folder.

## Check a trained brain

From the repo root:

```
python sim/chip/check_brain.py <brain.zip> [lesson]
```

The lesson is the name before `_seed` in the zip name (`dodge_boxes_seed0.zip` is `dodge_boxes`), unless you pass one. It uses validation rooms 2000 to 2199 only, never the exam rooms, and 10 looks per room.

It prints how many moves match SB3 for the float and the int8 brain, the worst score gaps, and the flash and RAM bytes of each. It then flies the lesson on all 200 validation rooms with the float brain and with the int8 math (success, hits and steps, like the lesson's exam). It also counts the moves where int8 chose differently from SB3 and the trips that ended differently from the float trip. It exits 0 only if all five rules pass:

- the float brain picks the same move as SB3 on every look
- the float scores are within 1e-5 of numpy
- the int8 scores are within 1e-4 of its own numpy math
- the int8 brain picks the same move as SB3 on at least 99% of looks
- the int8 brain flies the lesson within its own bars (success, hits and steps)

Otherwise it says which rule failed and exits 1.
