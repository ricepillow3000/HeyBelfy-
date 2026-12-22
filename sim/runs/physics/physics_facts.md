# Belfy's real physics vs her sim (HB-374)

Goal: make the sim move like her real body, so a brain trained in the sim works in a real room.

Nothing here is measured on Belfy yet. Every number is worked out from her parts list, the balloon's shape and published blimp research. Each one says how sure it is:

- **measured**: timed on the real Belfy (none yet)
- **from source**: a published number about the same kind of part
- **estimate**: worked out with the math below, from sources
- **guess**: a judgment call, no math behind it

No sim code changed. These are proposals until John's tests at the bottom say yes or no.

## The short version

Her sim body moves much faster than her real one. The real balloon pushes about 100 times weaker, glides about 20 times farther, and turns about 4 times slower with a 10 second wind-up. In the sim she stops in under a second. In a real room she drifts for meters.

## The table

| Constant (sim/python/belfy_env.py) | Now | Proposed | What it means for her | Sources | Confidence |
|---|---|---|---|---|---|
| `DT` | 0.1 s | 0.1 s (keep) | Her speed changes over 10 to 40 s, so 0.1 s steps are plenty. One flap takes 0.83 s at 1.2 flaps a second, so each step sees part of a flap, not a whole one. | firmware `FLAP_HZ = 1.2` on `john/sim-to-body` | estimate |
| `THRUST` | 0.6 m/s^2 | **0.005 m/s^2** (0.002 to 0.016) | Push from 4 flaps is about 1 mN (0.5 to 3 mN) on about 190 g of moving mass. | [Flappy paper](https://arxiv.org/html/2310.10853v2), [FS0307 specs](https://www.pololu.com/product/3420/specs), math 3 and 4 | estimate |
| `DRAG` | 1.0 1/s, straight-line (linear) | **drag that grows with speed squared: slowing = 0.29 x v^2, with 0.29 in 1/m** (0.19 to 0.34). If it stays linear: **0.08 1/s** (0.05 to 0.11) | At her speeds, air drag goes with speed squared. She loses half her speed every 2.4 m of coasting (2.1 to 3.6 m). | [NASA sphere drag](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-of-a-sphere), [Princeton drag notes](https://www.princeton.edu/~maelabs/hpt/mechanics/mecha_51.htm), [RGBlimp](https://arxiv.org/html/2306.04079v3), math 5 | estimate |
| `MAX_SPEED` | 0.3 m/s | **0.14 m/s** (0.07 to 0.29) | Her top speed comes from push vs drag. With the drag above, no hard cap is needed. | math 5 | estimate |
| time to top speed | about 0.7 s (sim) | **about 38 s to reach 90%** (27 to 59 s), covering about 3 m | She speeds up very slowly. In a 4 m room she may never reach top speed. | math 5 | estimate |
| coasting, flaps off | about 0.3 m (sim) | **about 6.7 m to slow to 0.02 m/s, over about 150 s** (3.9 to 14 m) | She glides across a whole room. A wall stops her before the air does. | math 6 | estimate |
| braking, flaps in reverse | about 0.4 s (sim) | **about 1.2 m and 20 s from top speed** (1.0 to 1.8 m, 14 to 31 s) | She can't stop fast. The brain must start braking a meter or more early. | math 6 | estimate |
| `TURN_RATE` | 2.0 rad/s (115 deg/s), instant | **about 0.5 rad/s top** (0.2 to 1.0), **reached over about 10 s** (7 to 16 s) | A 90 degree turn from still takes about 9 s (5 to 15 s). She keeps spinning after the flaps stop. | [RGBlimp](https://arxiv.org/html/2306.04079v3), math 7 | estimate |
| `GENTLE_SPEED` | 0.12 m/s | **0.06 m/s** | This is a rule for her brain, not physics. If her real top speed is 0.14 m/s, a 0.12 m/s line calls almost every bump gentle. A line at half her top speed still splits soft bumps from hard ones. A bump at 0.12 m/s carries only 1.4 mJ, so people are safe either way. The foil skin and flaps are what need care. | math 8 | guess |
| `BUMP_MIN_SPEED_CHANGE` | 0.05 m/s | no change yet | Its note says her IMU feels the bump, but the Prototype 1 parts list has no IMU. On the real body a bump can only show up in the 2 distance sensors. | `hardware/prototype-1/parts-and-weight.md` | from source (parts list) |
| `RADIUS` | 0.30 m | **0.35 m**, plus flaps reaching out 0.10 to 0.17 m | A 36" round foil balloon puffs up to about 0.70 m across and 0.42 m thick. | [Mylar balloon geometry](https://en.wikipedia.org/wiki/Mylar_balloon_(geometry)), math 1 | from source |
| `MAX_STEPS` (with `BAR_SPEED / MAX_SPEED`) | 400 x 0.5 / 0.3 = about 667 steps (67 s) | no change; it grows by itself to about 1430 steps (143 s) if `MAX_SPEED` drops to 0.14 | From still, crossing 4 m takes about 47 s. A trip with turns needs well over a minute. | math 5 | estimate |
| her moving mass (no constant yet) | (hidden in `THRUST`) | **about 190 g** going edge first (270 g going face first) | Floating trimmed, she weighs what the air she pushes aside weighs, about 140 g. Air she drags along adds 35% more. | [Mylar balloon geometry](https://en.wikipedia.org/wiki/Mylar_balloon_(geometry)), [Qualatex helium chart](https://cdn.shopify.com/s/files/1/2705/4268/files/Qualatex-Helium-Chart_5.pdf), math 1 and 2 | estimate |
| up and down trim (no constant, the sim is flat) | none | none yet | Being 1.5 g heavy pushes down about 15 times harder than her flaps push forward, so she'd sink about 0.5 m/s. A 1 C room change shifts her lift by about 0.4 g. | math 9 | estimate |
| room drafts (no constant) | none | none yet | Normal room air moves at up to 0.15 to 0.25 m/s, about her top speed. Fly with the AC, heat and fans off. | [ASHRAE 55](https://en.wikipedia.org/wiki/ASHRAE_55) | from source |

## The math

Air density is rho = 1.20 kg/m^3 and its kinematic viscosity is nu = 1.5e-5 m^2/s.

**1. Her size.** A "36 inch" foil balloon is two flat circles 0.914 m across, sealed at the edge. A sealed pair of circles puffs up to a known shape. Inflated radius r = a / 1.3110 and thickness = 2 x 0.5991 x r, where a is the flat radius ([Mylar balloon geometry](https://en.wikipedia.org/wiki/Mylar_balloon_(geometry))). With a = 0.457 m:
- r = 0.349 m, so 0.70 m across and 0.42 m thick
- volume = 2.7458 x r^3 = 116 L. Balloon charts list 4.0 to 4.4 cubic feet (113 to 125 L) for a 36" round ([Qualatex](https://cdn.shopify.com/s/files/1/2705/4268/files/Qualatex-Helium-Chart_5.pdf), [Burton and Burton](https://burtonandburton.com/education/charts/PDFs/Helium_Balloon_Chart.pdf)), so the shape math checks out.
- RGBlimp's Mylar balloon held 125 L with a 40.7 g skin ([RGBlimp](https://arxiv.org/html/2306.04079v3)), a close match for her envelope.

**2. Her mass.** Trimmed to float, her total mass (skin, helium, parts, clay) equals the air she pushes aside: 1.20 x 0.116 = **140 g**. Moving through air, she also drags some air along ("added mass"). For a sphere that's half the pushed-aside air. Her shape is a squashed ball (thickness / width = 0.60). Lamb's formula for a squashed ball gives 0.35 going edge first and 0.91 going face first (my numeric check gives 0.50 for a sphere, as it should). So her moving mass is 140 x 1.35 = **189 g** edge first, 140 x 1.91 = **267 g** face first. The wiring notes put the Pico "on the nose" and wires "along the middle seam", so edge first is the likely way she flies.

**3. Flap push, simple paddle model.** Each flap is Mylar, about 170 x 100 mm, swinging 80 degrees (plus and minus 40) at 1.2 flaps a second. It pushes fast for 35% of each flap and comes back slowly for 65% (firmware on `john/sim-to-body`). A paddle swinging at angle speed w pushes about 0.5 x rho x Cd x chord x w^2 x span^3 / 3, with Cd about 1.5 for a flat paddle.
- Fast stroke: w = 1.396 rad / 0.29 s = 4.8 rad/s. Slow stroke: 2.6 rad/s.
- Net per flap = (35% of the fast push) minus (65% of the slow push) = **0.50 mN** if the long side (170 mm) sticks out, **0.17 mN** if the short side does.
- All 4 flaps: **0.7 to 2.0 mN**. I use 1 mN as the middle and 0.5 to 3 mN as the range.
- The servo only needs about 0.004 kg-cm for this. It can give 0.5 kg-cm and swing 60 degrees in 0.10 s at 4.8 V ([FS0307 specs](https://www.pololu.com/product/3420/specs)), so it isn't the limit.

**4. Cross-check with a real flapping blimp.** Flappy is two 36" balloons with two 53 x 53 cm wings at 90 degrees and 1.25 flaps a second. It makes **17.3 g of push (about 170 mN) and flies up to 1.1 m/s** ([Flappy paper](https://arxiv.org/html/2310.10853v2)). Scaling one of its wings down to her flap by area x length^2 gives about **0.54 mN per flap**, close to the 0.50 mN above. Her flaps are much smaller, so she will be much slower than Flappy.

**5. Top speed and speeding up.** Drag = 0.5 x rho x Cd x A x v^2.
- Going edge first, her front area is about pi/4 x 0.70 x 0.42 = 0.23 m^2. A sphere's Cd is about 0.4 to 0.5 at these speeds ([NASA](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-of-a-sphere), [Princeton](https://www.princeton.edu/~maelabs/hpt/mechanics/mecha_51.htm)). A flatter body going edge first should do a bit better, but taped-on parts add some. RGBlimp, a winged Mylar blimp the same size, measured Cd x A = 0.243 x 0.25 = 0.061 m^2. I use **Cd x A = 0.09 m^2** (0.06 to 0.15).
- Reynolds number at 0.14 m/s: 0.14 x 0.70 / 1.5e-5 = about 6,300. That's in the range where drag goes with speed squared. Even at 0.02 m/s, squared drag is still about 9 times bigger than the slow-flow (Stokes) drag.
- Top speed: v = sqrt(2 x push / (rho x Cd x A)) = sqrt(2 x 0.001 / (1.2 x 0.09)) = **0.136 m/s**.
- For the range, 0.5 mN with 0.15 m^2 face first gives 0.075 m/s. 3 mN with 0.06 m^2 gives 0.29 m/s.
- Speeding up from still: v(t) = v_top x tanh(t / T), with T = mass x v_top / push = 0.189 x 0.136 / 0.001 = **26 s** (18 to 40 s). 90% of top speed takes 1.47 x T = **38 s**, over about 2.9 m.
- `THRUST` in sim units = push / mass = 0.001 / 0.189 = **0.0053 m/s^2**.
- Squared drag in sim units = 0.5 x rho x Cd x A / mass = 0.054 / 0.189 = **0.29 per meter**. Linearized at top speed, it's 2 x 0.29 x 0.136 = **0.08 1/s**, about 12 times weaker than `DRAG = 1.0`.

**6. Coasting and braking.** With only squared drag, speed falls as v(t) = v0 / (1 + 0.29 x v0 x t).
- Distance to slow from v0 to v1 = ln(v0 / v1) / 0.29. From 0.136 to 0.02 m/s: **6.7 m** over **150 s**. She loses half her speed every ln(2) / 0.29 = **2.4 m**.
- Braking with full reverse push from top speed: distance = ln(2) / (2 x 0.29) = **1.2 m**, time = pi/4 x 26 s = **20 s**. This assumes reverse pushes as hard as forward, which the firmware's swapped stroke should roughly do.
- Today's sim: from 0.3 m/s with `DRAG = 1.0`, she coasts 0.3 m and stops in about 3 s.

**7. Turning.** Turning works like a rowing boat: one side pushes harder.
- Turning push: the 1 mN on a lever of about 0.3 m gives 0.3 mN-m (0.1 to 1.05 mN-m).
- Spin inertia: skin 0.001, parts near the edge 0.003, helium 0.001 and air dragged along 0.002 kg-m^2. That's about **0.007 kg-m^2**. RGBlimp measured 0.010 to 0.030 kg-m^2 with wings and a gondola.
- Spin drag: a disk spinning on its own diameter feels drag of about (4/15) x rho x Cd x r^5 x w^2. With Cd 0.6 to 1.2, top spin is **0.48 rad/s (27 deg/s)**, with a range of 0.22 to 1.03 rad/s.
- Wind-up time to top spin = inertia x w / turning push = about **11 s**. A 90 degree turn from still takes sqrt(2 x 1.57 x 0.007 / 0.0003) = about **9 s**.
- RGBlimp measured spin damping of 0.014 to 0.050 N-m-s/rad with wings ([RGBlimp](https://arxiv.org/html/2306.04079v3)). Using its smallest value, she would top out at about 0.02 rad/s. Belfy has no wings, so I expect much less damping, but her real turn rate could land low.

**8. Gentle touch.** At 0.12 m/s she carries 0.5 x 0.189 x 0.12^2 = 1.4 mJ. At 0.05 m/s it's 0.24 mJ, about the energy of a paper clip dropped 3 cm. Bumps are harmless to people at any speed she can reach. `GENTLE_SPEED` only teaches her style, so I tied it to her new top speed. That part is a guess.

**9. Trim.** Each extra gram adds 9.8 mN of downward pull, about 10 times her whole flap push. Sinking speed = sqrt(weight / (0.5 x rho x Cd x A)):
- 0.1 g heavy sinks at 0.13 m/s
- 0.5 g heavy sinks at 0.30 m/s
- 1.5 g heavy sinks at 0.52 m/s

`parts-and-weight.md` aims for "1 to 2 g heavy". By this math, that sinks her about half a meter a second, so a slow sink needs trim within about 0.1 to 0.2 g. Air lift also changes about 0.41 g for each 1 C of room temperature, from 116 L x (1.20 minus 0.18) / 293.

## Cheap real tests John can do (phone video, tape measure)

1. **Coast:** tape marks every 0.5 m on the floor, give her a gentle push with the flaps off, and film from the side. Time each mark. How fast her speed drops sets `DRAG`.
2. **Top speed:** flaps full forward from still for 60 s down the longest room. The time between the last two marks gives top speed, and the first mark gives how fast she speeds up (`MAX_SPEED`, `THRUST`).
3. **Brake:** at top speed, flip to full reverse and film how far she goes before she stops.
4. **Spin:** one side only, filmed from below. Count seconds per full turn and how long the spin takes to start and to die out (`TURN_RATE`).
5. **Drag from a sink:** trim her to float, add one 0.10 g piece of clay (weighed on the 0.01 g scale) and time her fall over 1 m. Push 0.98 mN divided by 0.5 x 1.2 x v^2 gives her real Cd x A. Do this with the AC off, then on, to see how much the drafts matter.

## Sources

- Belfy's parts, flaps and firmware: `hardware/prototype-1/` on branch `john/sim-to-body` (README.md, parts-and-weight.md, shopping-list.md, wiring.md, firmware/belfy_pico/belfy_pico.ino)
- Mylar balloon shape: https://en.wikipedia.org/wiki/Mylar_balloon_(geometry)
- 36" round helium volume: https://cdn.shopify.com/s/files/1/2705/4268/files/Qualatex-Helium-Chart_5.pdf and https://burtonandburton.com/education/charts/PDFs/Helium_Balloon_Chart.pdf
- Flappy, a manta ray flapping-wing blimp (thrust 17.3 g, 1.1 m/s): https://arxiv.org/html/2310.10853v2
- RGBlimp, a Mylar balloon robot (125 L, 40.7 g skin, Cd 0.243 on 0.25 m^2, spin damping): https://arxiv.org/html/2306.04079v3
- FEETECH FS0307 servo specs: https://www.pololu.com/product/3420/specs
- Sphere drag: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-of-a-sphere and https://www.princeton.edu/~maelabs/hpt/mechanics/mecha_51.htm
- Added mass (sphere 0.5, Lamb's squashed-ball formulas): H. Lamb, Hydrodynamics (1932), section 373. I worked out the 0.35 and 0.91 myself from those formulas.
- Room air speeds: https://en.wikipedia.org/wiki/ASHRAE_55
- GT-MAB, the Georgia Tech indoor blimp, has drag and spin numbers measured by system ID, but I couldn't read the numbers from its PDFs: https://par.nsf.gov/servlets/purl/10212076 and https://www.gtsr.gatech.edu/gtsr-research/gt-mab/
