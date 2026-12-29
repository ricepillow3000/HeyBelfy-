# Belfy's blueprint

This is the one Belfy every helper and every simulator shares. She has never flown, so most of this is a guess.

**Fingerprint: `{FINGERPRINT}`**. It changes when any of her numbers change. Two results with the same fingerprint used the same Belfy.

{DOOR}

**How much we know:** {MEASURED} measured, {CHOSEN} chosen, {GUESSED} guessed.

`blueprint.py` writes this page from `body.json` and `blueprint_words.md`. Don't edit it by hand.

## How her parts talk

```mermaid
flowchart LR
  brain["Laptop brain"] -- "Wi-Fi: /cmd, her next move" --> chip["Pico, her chip"]
  chip -- "Wi-Fi: /status, what she sees" --> brain
  sensor["Distance sensors"] --> chip
  chip --> flaps["4 flaps"]
  flaps --> her["Balloon and air"]
  her -- "how far the wall is" --> sensor
  brain <-- "the same moves and readings" --> twin["Simulator twin: real_body.py and fast.py"]
  sheet["body.json, her numbers"] --> twin
```

## 5 rules for helpers

1. Read this page first.
2. Never type a number that's in here. Read it from `body.json`.
3. Write the fingerprint in every RESULTS.md.
4. Only a real measurement turns GUESS into MEASURED.
5. Change one thing at a time.

## The loop

1. **Measure** one guess on the real Belfy.
2. **Put it in** `body.json`: the number, MEASURED, who and when. Then run `blueprint.py`.
3. **Practise** in the simulator with the new number.
4. **Judge** it: `judge_real.py` listens to real and pretend readings and tries to tell them apart.
5. **Fly**, film it, and go back to 1.

Run `blueprint.py --check` before you trust this page.

## Where our own sums disagree

Nobody has measured these. The newer sums let her flaps push less as she speeds up. Flights with `like_chip` on use the newer ones, the rest still use the older ones. [FLIGHT.md](../sim_to_real/FLIGHT.md) has both.

{CLASHES}

## Her numbers

MEASURED is from the real Belfy. CHOSEN is a setting we picked in her chip's program, so it says nothing about her body. GUESS is everything else. Low and high are how far off a guess could be. Steers a flight means `real_body.py` or `fast.py` reads it. Where each number comes from is in `body.json`.

{TABLES}
