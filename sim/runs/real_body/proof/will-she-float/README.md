# Will she float? How to check this yourself

Run from the repo root, with the sim's python:

    bash sim/runs/real_body/proof/will-she-float/rerun.sh > out.txt

Then compare out.txt with output.txt here.

RED checks (both failed before the fix):

1. Too heavy still flew: `git checkout c97da28` then
   `python -m pytest -q sim/runs/real_body/test_pretend_pico.py -k heavier_than` gives `assert [True, True] == [True, False]`.
2. Body still 28 inch: on this branch, `git show origin/main:sim/runs/real_body/body.json > /tmp/old.json`, put it in
   place of body.json, and `python -m pytest -q sim/runs/real_body/test_body.py -k keys_the_brain` gives
   `assert 28 == 36` (red_36_inch.txt).

Product pages read on Dec 22, 2026:

- pololu.com/product/3420, FEETECH FS0307: "4.4 g". The page doesn't say if the lead is in that.
- adafruit.com/product/3898, 400 mAh battery: "Weight: 8.2g".
- adafruit.com/product/4654, MiniBoost 5V: "Product Weight: 1.0g".
- adafruit.com/product/1131, battery extension cable 500 mm: no weight on the page. NOT in body.json until someone weighs it.
