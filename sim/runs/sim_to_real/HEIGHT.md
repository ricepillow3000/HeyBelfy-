# Can Belfy stay at one height?

24 December 2026. She has never flown. **Measured** means someone measured it on a real thing. **Worked out** means math. **Guess** means a guess. **(s)** after a link means I only saw that number in search results, not on the page.

**No, not by trimming alone.** 0.1 g off puts her on the floor or the ceiling in about 25 seconds, and normal heating moves her lift about 0.25 g. The fix I'd pick is a tiny fan that pushes up, with her second sensor pointing down. Until then, a light wire hanging to the floor holds her for tests, but it slows her a lot or stops her.

`height.py` works out the numbers and `test_height.py` checks it on easy known cases.

## 1. What changes her lift?

First question: is the balloon tight or wrinkled?

- **Tight:** it can't grow, so warm air around it lifts her less. 1 °C = **0.47 g** (worked out: 1.2 g/L x 116 L / 295).
- **Wrinkled:** the gas grows with the room's air, so warmth and air pressure change almost nothing. A leak costs the full 1.2 g for each 1% of helium.

So "1 °C is 0.5 g" in our notes only holds for a tight balloon. A new one is tight for some days (guess).

| What | 10 minutes | 1 hour | 1 day | How sure |
|---|---|---|---|---|
| Heating on and off, tight | 0.24 g | 0.24 g | 0.9 g with a 2 °C cooler night | A thermostat swings about [0.5 °C](https://support.google.com/googlenest/answer/9233450) (s). The night is a guess |
| Floating into the next room, tight | 0.5 g | 0.5 g | 0.5 g | Rooms were [1.1 °C apart](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=929998) on average (measured, one test house, heating season) |
| Air pressure, tight | 0.01 g | 0.04 g | 0.9 g | A January day in the Southeast shifts it [0.19 inches, or 6.4 hPa](https://www.weather.gov/media/owp/oh/hdsc/docs/TP56.pdf) (measured, usual spread). 0.138 g per hPa (worked out). The two short ones are an even share |
| Helium leaking, wrinkled | under 0.01 g | 0.03 to 0.05 g | 0.6 to 1.2 g heavier | [0.5 to 1% a day](https://www.physicsforums.com/threads/creating-a-long-life-helium-balloon.979148/), a weak source |
| Helium leaking, tight | 0 | under 0.01 g | 0.1 to 0.2 g **lighter** | Same size, less gas to carry (worked out) |
| Damp air, like a shower or cooking | 0.07 g | 0.07 g | 0.2 g | 0.071 g less lift for each gram of water in a cubic meter (worked out). 1 to 3 grams is a guess |
| Sun on her | up to 3 g lighter, wrinkled | same | same | Guess: 21 W soaked in warms her about 6 °C. Foil soaks up [0.18](https://ntrs.nasa.gov/api/citations/19700027301/downloads/19700027301.pdf) (s) of it. Tight: no lift change, but 2% more pressure, so keep her out of the sun |
| Warm battery and motors | under 0.3 g lighter, wrinkled | same | same | Worked out: 2 W, as if all of it went into her gas. Tight: about 0 |
| Dust | 0 | 0 | 0.003 g | [6.75 mg a square meter a day](https://doaj.org/article/d6a20737f7a240f09d289ad0de5752e9) (s) |

Heat off and doors shut: a few hundredths of a gram in 10 minutes. Heat on: about 0.25 g. In a day: about 1 g either way (all worked out).

**Warm air near the ceiling can help.** A tight balloon that rises into warmer air loses lift, so it stops. With 0.65 °C a meter, 0.1 g off moves her 28 cm and then she stays (worked out). But that house showed [no big layers with its normal ducts, and 1.3 °C at most with small fast ones](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=929998) (measured). So don't count on it.

## 2. How fast does she drift?

All worked out, in still air with the same air from floor to ceiling. Up and down are the same.

| Off by | 20 cm away after | 1 m away after | Final speed |
|---|---|---|---|
| 0.05 g | 15 to 25 s | 35 to 103 s | 1 to 6 cm/s |
| 0.1 g | 11 to 15 s | 25 to 54 s | 2 to 9 cm/s |
| 0.3 g | 6 to 7 s | 14 to 22 s | 6 to 16 cm/s |

- I trust the fast end. Our notes said 2 cm/s at 0.1 g, from [Georgia Tech's drag](https://par.nsf.gov/servlets/purl/10212088). They measured it with a 2 g pull, so about 40 cm/s. At that speed both drag rules agree. Slower than that, [physics_facts.md](../physics/physics_facts.md) says drag goes with speed squared, and that's much weaker.
- So in a 10 minute trip, 0.1 g off keeps her within 1 m for about 4 to 9% of it, not 20%.
- Rising air carries her up at its own speed, trimmed or not.
- For main: the same rule is used for flying ahead. With squared drag she'd do about 6.5 cm/s at full power, not 4.7.

## 3. How do others hold height?

Every indoor blimp I read about needs power to hold height. [Georgia Tech](https://par.nsf.gov/servlets/purl/10212088) balances to zero, then "altitude control solely with motor thrust". [MochiSwarm](https://arxiv.org/html/2503.03077v1) tilts two motors and reads air pressure. [Flappy](https://arxiv.org/html/2310.10853v2) tips its nose with a tail, which needs speed. A [balloon toy patent](https://patents.google.com/patent/US4547167A/en) has people peel off small weights as the gas leaks.

| Way | Does it fit her? |
|---|---|
| **Small fan up, second sensor down** | **Best.** In my sums she stays within 5 cm while her lift changes 0.5 g. A [2.7 g motor](https://www.bitcraze.io/documentation/hardware/spare_part_bundle/spare_part_bundle-datasheet.pdf) (s) gives [up to about 15 g](https://www.bitcraze.io/2022/10/thrust-upgrade-kit-for-the-crazyflie-2-1/) (s), and she needs 0 to 2. Set her 0.6 g heavy: if the fan dies she sinks to the floor in 10 to 13 s and never sticks to the ceiling. About 4 g with its switch (guess). It's an **idea**: not on the parts list, and it needs new code |
| Flaps that push up | Too weak. All 4 turned to push straight up give 0.06 g at normal power and 0.16 g at full (worked out). Heating alone beats that |
| Tipping her nose | Far too weak at 5 cm/s, about 0.01 g or less (worked out) |
| Second sensor alone | It only sees the drift. It's needed for the fan |
| Top-up at the charger | No. It charges a battery. It has no helium and can't add or take weight |
| **Wire or string on the floor** | Holds height with no code, but costs most of her speed. See below |

### The wire, tested hard

Each cm she rises lifts one more cm of wire, so she stops by herself. Her own black wire is about 1.1 g a meter (guess in our notes), so **0.011 g a cm**. All below is worked out.

- **It works for height.** 0.1 g moves her 9 cm. 0.25 g moves her 23 cm.
- **It needs spare wire on the floor.** With 10 cm down there, 0.25 g more lift pulls it all up and she goes to the ceiling. She needs 30 cm to live with the heating on.
- **It rubs.** At normal power her flaps push 0.6 mN. If the wire's grip is 0.4 (a guess, floors and strings run from about 0.2 to 0.6), 10 cm on the floor cuts her from 2.4 to 0.7 cm/s and 15 cm stops her. At full power 10 cm costs about a quarter and 30 cm stops her or nearly does.
- **So she can hold height or fly well, not both.** A plus: it also stops room air from carrying her away.
- **Carpet and chairs:** carpet grips more, and a wire around a chair leg holds her. Her flaps can't pull free.
- **Charger, sofa, stairs:** over a table the wire piles up on the top, so she climbs to a wire's length above it and can't land on a charger there. On stairs she follows each step, and the wire can catch on the edges.
- **Pets:** string can [badly hurt a cat's gut](https://vcahospitals.com/know-your-pet/linear-foreign-body-in-cats) (s). No loose wire around pets or small kids.
- **Looks:** like a balloon on a string. Fine for tests, not for "she floats".
- **Best use:** a height holder while she rests, a safety line, and a scale you can read. 1 cm of wire is 0.01 g.

## 4. The one test at home

Use a 28 inch balloon you already have, if it still lifts a cup, the black wire, coins, tape, the kitchen scale and a baking tray. No motors, no pets in the room.

1. Cut 2 m of black wire and weigh it. Turn the heat and fans off and shut the doors.
2. Tape one end under the balloon and hang the cup there. Add coins, then bits of tape, until about half the wire lies on the floor.
3. Wait 5 minutes. Write down the room's temperature and how high the wire's top end is. Do it again after 10 minutes and 1 hour.
4. Turn the heat back on. Write both down again after 1 more hour and the next morning. Also write "tight" or "wrinkled".
5. Lay the wire on the tray and tip it until the wire slides. Write how high that end is and how long the tray is.

**Reading it:** 10 cm is about 0.11 g, and a 36 inch balloon changes about 2.1 times as much. If the 28 inch one moves under 5 cm in the hour with the heat off, and the tray's end is lower than a fifth of its length, a wire is good enough for first flights. If not, she needs the fan. Tight and 1 °C warmer should drop it about 20 cm.

## 5. What the simulator needs, smallest first

1. **One rule, now:** "she keeps her height only if something holds it." Without a fan or a wire, a flat score only counts for about the first 25 seconds of a trip. Write that beside the scores. No code.
2. **If she flies with the wire:** one steady rub that slows her, 0.2 to 0.7 mN, and a fresh draw each trip. That may change which brain wins, so I would add it then.
3. **True up and down:** only once the fan is picked, and then one height number is enough. `height.py` already has it. It matters for tables and lamps, not for the brain race.

## Still a guess

Her drag this slow, how tight her balloon stays, the wire's real grams and grip, what the fan weighs with its switch, how it sounds, and the lift swings in John's own rooms. The fan was only tried in my sums, with a perfect motor.
