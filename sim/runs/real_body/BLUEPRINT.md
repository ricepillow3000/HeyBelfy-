# Belfy's blueprint

This is the one Belfy every helper and every simulator shares. She has never flown, so most of this is a guess.

**Fingerprint: `c894b1c9`**. It changes when any of her numbers change. Two results with the same fingerprint used the same Belfy.

**Does she fit through a door? No.** The door is 0.71 m open. She's 0.9 m wide while flapping and 0.81 m with her flaps still. How sure: GUESS. Our flights don't know about the flaps yet. They fly a bare balloon, 0.70 m wide.

**How much we know:** 8 measured, 12 chosen, 37 guessed.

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

- `top_speed_m_s` is 0.14 m/s. `top_speed_flat_m_s` is 0.047, outside our own low and high, 0.075 to 0.29. To settle it: fit_flight.py fly, FLIGHT.md test 6.
- `turn_rate_rad_s` is 0.48 rad/s. `turn_rate_flat_rad_s` is 0.14, outside our own low and high, 0.22 to 1.0. To settle it: fit_flight.py turn, FLIGHT.md test 7.

## Her numbers

MEASURED is from the real Belfy. CHOSEN is a setting we picked in her chip's program, so it says nothing about her body. GUESS is everything else. Low and high are how far off a guess could be. Steers a flight means `real_body.py` or `fast.py` reads it. Where each number comes from is in `body.json`.

### Her size, lift and weight

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `balloon_diameter_in` | 36 | 35.4 | 36.9 | inch | GUESS | yes | tape measure, PARTS-DAY.md step 13 |
| `balloon_count` | 1 |  |  | balloons | GUESS | yes | count them, PARTS-DAY.md step 13 |
| `balloon_layout` | side_by_side |  |  | side_by_side or stacked | GUESS | yes | look at her. It only matters with 2 balloons |
| `moving_mass_kg` | 0.19 |  |  | kg | GUESS |  | no way yet |
| `lift_g` | 70.0 | 66.0 | 79.0 | g | GUESS | yes | coins and a scale, PARTS-DAY.md steps 15 and 16 |
| `part_pico_buzzer_sensor1_g` | 6.8 | 6.8 | 6.8 | g | MEASURED | yes | done |
| `part_sensor2_g` | 2.4 | 2.4 | 2.4 | g | MEASURED | yes | done |
| `part_flap_motors_g` | in between | 19.6 | 22.0 | g | GUESS | yes | scale, PARTS-DAY.md step 6 |
| `part_flaps_g` | in between | 3.0 | 4.0 | g | GUESS | yes | scale, PARTS-DAY.md step 9 |
| `part_battery_g` | 8.2 | 8.2 | 8.2 | g | GUESS | yes | scale, PARTS-DAY.md step 5 |
| `part_booster_g` | 1.0 | 1.0 | 1.0 | g | GUESS | yes | scale, PARTS-DAY.md step 7 |
| `part_switch_capacitor_resistors_g` | in between | 1.3 | 2.0 | g | GUESS | yes | scale, PARTS-DAY.md step 8 |
| `part_wire_g` | in between | 8.5 | 11.5 | g | GUESS | yes | scale, PARTS-DAY.md step 10 |
| `part_tape_g` | in between | 2.0 | 4.0 | g | GUESS | yes | scale, PARTS-DAY.md steps 11 and 43 |
| `part_turn_sensor_g` | in between | 0.0 | 0.6 | g | GUESS | yes | leave it off and write [0, 0], PARTS-DAY.md part 1 |

### How she moves

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `thrust_m_s2` | 0.0053 | 0.0019 | 0.016 | m/s^2 | GUESS | yes | fit_flight.py fly, FLIGHT.md test 6 |
| `drag_per_m` | 0.29 | 0.19 | 0.34 | 1/m | GUESS | yes | fit_flight.py glide, FLIGHT.md test 4 |
| `top_speed_m_s` | 0.14 | 0.075 | 0.29 | m/s | GUESS |  | fit_flight.py fly, FLIGHT.md test 6 |
| `top_speed_flat_m_s` | 0.047 | 0.03 | 0.07 | m/s | GUESS |  | fit_flight.py fly, FLIGHT.md test 6 |
| `turn_rate_rad_s` | 0.48 | 0.22 | 1.0 | rad/s | GUESS | yes | fit_flight.py turn, FLIGHT.md test 7 |
| `turn_rate_flat_rad_s` | 0.14 |  |  | rad/s | GUESS |  | fit_flight.py turn, FLIGHT.md test 7 |
| `spin_up_s` | 11.0 | 6.9 | 16.0 | s | GUESS | yes | fit_flight.py turn, FLIGHT.md test 7 |
| `flap_curve` | 2.0 | 1.0 | 2.0 | exponent | GUESS |  | no way yet |
| `flap_fold` | 1.0 | 0.0 | 1.0 | share of the flap left on the way back | GUESS |  | FLIGHT.md's back test shows if the film folds, not how much |
| `flap_swing_m_s` | 0.39 |  |  | m/s | GUESS |  | fit_flight.py stick, worked back from the speed it prints |
| `flap_arm_m` | 0.54 |  |  | m | GUESS |  | no way yet |

### Doors

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `width_flapping_m` | 0.9 |  |  | m | GUESS |  | tape measure, FLIGHT.md's doorway check |
| `width_still_m` | 0.81 |  |  | m | GUESS |  | tape measure, FLIGHT.md's doorway check |
| `door_open_m` | 0.71 |  |  | m | GUESS |  | tape measure, FLIGHT.md's doorway check |

### Her distance sensors

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `sensor2_left_deg` | 28 | 25 | 31 | degrees to her left of her nose | GUESS | yes | tape measure, PARTS-DAY.md step 42 |
| `sensor_max_m` | 3.0 | 0.76 | 3.0 | m | GUESS | yes | record_nose.py and judge_real.py, but their spots stop at 2.4 m |
| `sensor_min_m` | 0.04 |  |  | m | GUESS |  | no way yet |
| `sensor_fov_deg` | 27 | 19.3 | 27 | deg | GUESS | yes | record_nose.py's box spots and judge_real.py |
| `sensor_noise_m` | 0.02 | 0.0016 | 0.02 | m | GUESS | yes | record_nose.py and judge_real.py |
| `sensor_dropout` | 0.05 | 0.0 | 0.05 | share of readings | GUESS | yes | record_nose.py and judge_real.py |

### The room's air

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `draft_m_s` | 0.05 | 0.011 | 0.1 | m/s | GUESS | yes | fit_flight.py glide, the room_air_m_s it prints |
| `draft_turn_range_s` | in between | 30 | 120 | s | GUESS | yes | no way yet |

### Wi-Fi

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `wifi_delay_ms` | 50 | 0 | 100 | ms | GUESS | yes | record_nose.py saves how long each answer took |
| `wifi_loss_rate` | 0.02 | 0.0 | 0.1 | share of messages | GUESS | yes | record_nose.py saves which answers never came |

### What's on her today

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `buzzer_present` | yes |  |  | yes/no | MEASURED |  | done |
| `front_present` | yes |  |  | yes/no | MEASURED | yes | done |
| `left_present` | no |  |  | yes/no | MEASURED | yes | done |
| `flap_motors_present` | no |  |  | yes/no | MEASURED |  | done |
| `balloons_present` | no |  |  | yes/no | MEASURED |  | done |
| `battery_v` | 0 |  |  | V | MEASURED |  | done |

### Chosen in her chip's program

| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |
|---|---|---|---|---|---|---|---|
| `sensor_far_mm` | 9999 |  |  | mm | CHOSEN | yes | her program |
| `stop_mm` | 450 |  |  | mm | CHOSEN | yes | her program |
| `slow_mm` | 900 |  |  | mm | CHOSEN | yes | her program |
| `escape_ms` | 1200 |  |  | ms | CHOSEN | yes | her program |
| `quiet_ms` | 500 |  |  | ms | CHOSEN | yes | her program |
| `ramp_per_s` | 1.5 |  |  | power/s | CHOSEN | yes | her program |
| `default_power` | 0.6 |  |  | power | CHOSEN | yes | her program |
| `escape_power` | 0.6 |  |  | power | CHOSEN | yes | her program |
| `escape_turn` | 0.5 |  |  | power | CHOSEN | yes | her program |
| `slow_share` | 0.3 |  |  | share of power | CHOSEN | yes | her program |
| `slow_turn` | 0.4 |  |  | power | CHOSEN | yes | her program |
| `flap_hz` | 1.2 |  |  | flaps/s | CHOSEN |  | her program |
