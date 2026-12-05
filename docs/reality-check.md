# HeyBelfy reality check (v1, 5 Dec 2026)

**Short answer:** Belfy is buildable as a *digital* creature now and as a *floating* robot only if she is big (about 90 cm long) or very light on parts. The alarm idea is the strongest business hook, but it doesn't need floating to work, so test it first with something cheap.

Numbers marked "about" are estimates to check with a scale, not facts.

## 1. The helium math (the biggest risk)

Helium lifts about **1.04 grams per liter** of balloon (air 1.20 g/L minus helium 0.17 g/L, room temperature, sea level). So the body size decides everything.

| Body (oval, L x W x H) | Helium | Total lift | Skin (foil, about 40 g/m²) | Left for parts |
|---|---|---|---|---|
| 40 x 28 x 28 cm (cute desk size) | 16 L | 17 g | about 13 g | **about 4 g** |
| 60 x 40 x 40 cm | 50 L | 52 g | about 27 g | **about 25 g** |
| 90 x 55 x 55 cm | 143 L | 148 g | about 55 g | **about 93 g** |
| 120 x 70 x 70 cm | 308 L | 319 g | about 92 g | **about 227 g** |

What the parts weigh (about, smallest hobby parts):

| Part | Grams |
|---|---|
| Tiny board with Wi-Fi + camera (ESP32-S3 class) | 4-8 |
| Battery, 1 cell 300 mAh | 7-9 |
| 2-3 tiny motors + guarded props | 8-12 |
| 2 fin movers (micro servos) | 4-6 |
| Speaker | 2-5 |
| Distance sensors | 2-4 |
| Wires, frame, trim weight | 8-15 |
| **Total** | **about 35-60 g** |

**What this means**

- A palm-sized floating Belfy **cannot carry a camera and a brain.** Plan for about 90 cm long, or move the brain and camera to the dock and keep only motors, speaker, touch and radio onboard.
- **Latex or silicone skin won't float.** Latex about 0.2 mm thick weighs about 190 g/m², so a 90 cm body's skin alone (about 260 g) is heavier than all its lift (148 g). It also leaks helium within a day. Use foil (metalized nylon/PET) for the gas bag and a thin fabric or flocked look on top for softness.
- **Backflips** are very hard: a blimp wants to stay upright. Treat it as a stretch goal, not a promise.

## 2. Other hard parts

| Risk | Why it matters | What to do |
|---|---|---|
| Battery life | Small battery + motors + camera + Wi-Fi: about 30-60 min of active flying | She rests docked most of the day; the alarm only needs a few minutes of flying |
| Drafts and ceiling fans | Room air can push her as fast as she can fly | Detect "being pushed", go home, never fly with the fan on (rule, not learning) |
| Helium leaks | Foil balloons lose lift over weeks; latex in a day | Measure it yourselves (test below) before planning "Belfy Pods" |
| Helium refills as a business | Shipping compressed gas has rules and costs; small cartridges hold little | Compare: user's own party tank vs. a new sealed envelope vs. pods. Don't promise pods yet |
| Safety | Props near faces, kids, pets (cats will hunt her), battery near a bed | Fully guarded props, soft landing when anything fails, emergency stop on her body |
| Privacy | A camera in a bedroom | Camera optional, on-device only, a physical shutter, a light when it's on |
| Price | Similar companion robots cost hundreds; some companies (Anki, Jibo) shut down | Keep the first version simple and prove people want it before building hardware |

## 3. What already exists (learn from it)

- **Clocky**: a rolling alarm clock that runs away so you must get up. Proves the "get out of bed" alarm has buyers, and it's cheap. Belfy must beat it on fun, not just function.
- **Alarm apps with missions** (like Alarmy): make you scan or solve something to stop. Your pitch says "no phone", which is the difference.
- **Air Swimmers**: helium RC fish toys with a flapping tail, sold for years. Proves a cheap floating, finned toy works, but it carries almost nothing and is over a meter long.
- **Festo AirPenguin** (2009): helium robot penguins that swim through the air with fins. Your closest look-alike, built by an engineering company as a showpiece.

## 4. Is reinforcement learning the right tool?

Yes for learning, content and smart behavior; no for safety. Normal robots fly home with simple control math, not learning. Plan:

- **Rules** (written code): speed limit, stay away from faces, go home on low battery, stop button, alarm logic.
- **Learning** (RL): smooth flying in drafts, finding the nest, playful moves, choosing reactions.
- Always compare learned Belfy to a simple rule-based Belfy. Learning has to win on a number to stay.

## 5. The big idea: split "floating" from "alarm"

The value of the alarm is **distance** (you must get up), not **floating**. A Belfy that sits on a shelf across the room does that today with a speaker and a touch sensor. So:

1. **Test the alarm now** with a cheap stand-in (a plush with a Bluetooth speaker + the touch-to-stop idea, or your phone hidden across the room playing Belfy sounds). Do people actually get up and stop scrolling?
2. **Test floating physics now** with a $20-40 foil balloon and a kitchen scale. Real numbers in two weeks instead of late 2027.
3. Keep the digital Belfy as the content engine and the brain.

## 6. The next 30 days (5 Dec 2026 - 4 Jan 2027)

| When | What | Owner | Done when |
|---|---|---|---|
| Sat 5 - Sun 6 Dec | Post the reels + trial reels; reserve @heybelfy handles and domain | Both | Posted; handles saved |
| Mon 7 Dec | Waitlist page live; pin a comment on each reel | John | Signup works on a phone |
| By Fri 11 Dec | Each fills their own workbook (sections 01-04, 12-13, 18 first) | Both | Two filled copies |
| Sat 12 Dec | Compare workbooks, write 5 decisions in the decision log | Both | Decision log has 5 rows |
| 12-26 Dec | Helium test: 36" foil balloon, weigh lift on day 1, 3, 7, 14 | Founder 2 | A leak chart |
| 12-26 Dec | 10 interviews about mornings (not about Belfy first) | Founder 1 | 10 notes |
| 12-26 Dec | Digital Belfy Level 1 devlog + Level 2 (walls/furniture) | Both | Video + success numbers |
| 27 Dec - 3 Jan | Alarm stand-in test: 5 people, 5 mornings | Both | Did they get up? Did they skip the phone? |
| Sun 4 Jan | Go / change / pause meeting with the numbers below | Both | Written decision |

**Go signals (pick your real targets together):** 300+ waitlist signups, 10%+ of profile visitors sign up, 6 of 10 interviewees describe the morning scrolling pain unprompted, 3 of 5 alarm testers say they'd keep using it. **Change signals:** people love the character but not the alarm (then: study buddy / pet first), or the helium test shows big leaks (then: a shelf or wheeled Belfy first).

## Sources and how to check

- Helium lift: air density about 1.204 g/L and helium about 0.166 g/L at 20 °C, 1 atm (standard physics tables).
- Part weights: typical hobby part listings (check the exact parts you buy).
- Skin weights: foil balloons vs. latex thickness x density (about 950 kg/m³). Weigh your own samples.
- Battery life: rough estimate from small motor and camera board current; measure on the bench.
