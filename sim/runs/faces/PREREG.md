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
