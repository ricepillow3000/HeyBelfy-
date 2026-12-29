# Make pretend Belfy act like the real one

28 December 2026. Web research and sums. Nothing was flown or practised.

**Hang the balloons on string and film them swing, then twist.** It's free and checks both numbers we got badly wrong. Then practise with small spreads around them.

## Ideas, best gain for the cost first

### Free today

| Idea | What others measured | Test and pass line | Proves it wrong |
|---|---|---|---|
| **1. Swing and twist** | Real blimp, 0.7 m wide. [7 swings](https://par.nsf.gov/servlets/purl/10212076) agreed within about 1% on tipping weight, 16% on tipping drag. [Drops](https://par.nsf.gov/servlets/purl/10212088) showed it drags along extra air, 37% of its own weight edge first | 4 clips each, 40 min. Clips agree within 15% | String alone slows it as fast |
| **2. Weigh, then spread less** | Real small drone. Path miss: [2.8 cm measured](https://arxiv.org/abs/2412.11764), 6.6 cm with weight spread 30%. Weight 30% wrong failed, even with spreading | Weigh parts twice, 20 min. Within 0.5 g | The narrow brain does worse on real clips |
| **3. Nose on real things** | Real sensor. Wobble: [1.5 mm at best](https://lucask07.github.io/pdf/JSEN2971595.pdf), [under 5 cm on people](https://arxiv.org/abs/2403.19705) up to 2.5 m. [ST's sheet](https://www.makerguides.com/wp-content/uploads/2024/10/VL53L1X-Datasheet.pdf), Medium mode like hers, white card: 2.9 m dark, 0.76 m strong light. | 30 min. 9 of 10 readings inside our pretend sensor's range | It misses on plain walls too |
| **4. Room air** | [Seven real homes](https://www.aivc.org/sites/default/files/airbase_2778.pdf). Middle 5.3 cm/s in the six lived-in ones, top 57. Fan heat took one from 1.5 to 8.1, another from 5.8 to 6.2 | Bubbles, 20 min. Two tries within 2 cm/s | Bubbles side by side disagree |
| **5. The judge** | Real wheeled robot. Simulator and real scores matched [0.18 out of 1, then 0.84](https://arxiv.org/abs/1912.06321) after fixing 2 settings | `judge_real.py` on idea 3's wall clips. Top of its range is 60% or less | It can't tell, but we can |

### When motors come

| Idea | What others measured | Test and pass line | Proves it wrong |
|---|---|---|---|
| **6. Push on a hanging stick** | Real flapping wing: [17.3 g of push](https://arxiv.org/html/2310.10853v2). In idea 2's study, push 30% wrong missed by 10.7 cm, or 3.5 with spreading | FLIGHT.md's table test, 6 clips. Within 25% of our sum | It turns the wrong way |

### First flight

| Idea | What others measured | Test and pass line | Proves it wrong |
|---|---|---|---|
| **7. Replay her moves, fit the ranges** | Real robot arm: [37 s of data](https://arxiv.org/abs/2201.08434) beat plain spreading | Fit 6 clips, hide 2. Hidden path within 20 cm after 30 s | Hidden clips don't improve |
| **8. Learn a small fix** | Real blimp: [62% less error](https://arxiv.org/html/2404.18580v2) on settings it practised, 7% on ones next to them. Real legged robot, under 5 min of data: [2 m of drift fell to 0.4](https://arxiv.org/abs/2604.11090) | After idea 7. 20% less error on hidden moves | It only helps on moves it saw |

## The 5 numbers to measure first

Phone still, ruler in the picture, fans off. Do each 4 times.

**1. Drag: the swing**
1. If a balloon still floats, keep its helium. Tie it to something heavy and swing it upside down.
2. If it's flat, gently blow in air with a straw. Stop while it's still soft.
3. Hang it from 1.5 m of string, thin edge facing the way it swings.
4. Pull it 25 cm, let go, film 60 seconds from the side.
5. Swing a wad of tape too, to see what the string costs.

*Expect (worked out for air inside; 15 g of foil is a guess):* 5.7 s a swing if she drags 37% extra air, 5.0 s if none. The swing shrinks to a fifth in about 31 s.

**2. Turning drag: the twist**
1. Tape the two balloons into her stacked shape. Tape 10 nickels under the middle.
2. Hang her from two strings, 20 cm apart and 1.5 m long.
3. Twist her a quarter turn, let go, film 2 minutes from below.

*Expect (worked out):* about 5 s a twist. With today's guess it shrinks to a third in about 107 s. If turning drag is 10 times bigger, that takes 11 s, and SHAPES.md says she turns at 0.26 rad/s, not 0.63.

**3. Weight:** balance a ruler on a pencil, part on one end, coins on the other. A US nickel is 5 g (from memory). Weigh the foil too.

**4. Sensor:** do SIM_OR_REAL.md's 10 minute card. Then read a wall, dark cloth and window glass at 0.5, 1, 1.5 and 2 m. Try the wall at 45 degrees and in sun. Count every 9999.

**5. Room air:** blow soap bubbles through a straw and film them passing the ruler. Count only sideways speed, because they sink. Try mid room, a doorway and a heater, heat off then on. My own idea, untested.

## What this changes

- Put numbers 1 and 2 in `body.json` as ranges. Repeat with cardboard flippers taped on.
- Keep wide spreads for push, air and light until they're measured.

## What I couldn't find

- A real blimp with paddles under its belly.
- Spin drag for a plain balloon turning in place. A [winged one](https://arxiv.org/html/2306.04079v3) has 0.014 N m s.
- This sensor's error at an angle, on glass or on a mirror.
- The 2006 indoor blimp paper on this exact problem. Its site refused me.

**How I read:** parts of each paper, none whole. A page reader summed up ideas 5, 6 and 7 and the winged blimp, so check those first.
