"""The size-based body numbers for one or more round foil balloons, scaled from sim/runs/physics/physics_facts.md's 36 inch working.
Run: python balloon.py 28 2 side_by_side   prints what body.json should hold for two 28 inch balloons side by side.

Every number is worked three ways, slow end, middle and fast end, and the middle goes in body.json's value:
  size (math 1): radius = flat radius / 1.3110, air pushed aside = 1.20 x 2.7458 x radius^3 a balloon
  moving mass (math 2): that air plus 35% dragged along going edge first, 91% face first (the slow end), for every balloon
  push (math 3): the same 4 flaps however many balloons, 0.5, 1 and 3 mN
  drag (math 5): Cd x A of 0.15 (face first), 0.09 and 0.06 m^2 (RGBlimp) at 36 inch, grown with front area. Stacked,
      every balloon's edge meets the air. Side by side, the back balloons hide behind the front one, so only one edge does
  turning (math 7): lever 0.3 m and turning push 0.1, 0.3 and 1.05 mN m at 36 inch, grown with size; the flaps sit on
      the balloons' sides, so more balloons don't make the lever longer. Every balloon spins against spin drag
      4/15 x 1.20 x Cd x radius^5 with Cd 1.2, 0.8 and 0.6, and has spin weight 0.007 kg m^2 at 36 inch, from skin
      (grows with size^4), parts near the edge (size^2), helium and dragged air (size^5). A balloon whose middle sits
      d from hers also swings around her middle: drag 0.5 x 1.20 x Cd x A x d^3 and weight moving mass x d^2
  lift (parts-and-weight.md): 1.02 g a liter of helium, minus two flat foil circles at 40, the fitted foil and 30 g a square
      meter, every balloon. The fitted foil is the one that makes two 28 inch balloons lift what John and MJ measured on
      Dec 22 (hardware/prototype-1/progress/2026-12-22-sensor-and-balloons: about 26 g and 26.3 g, MEASURED_LIFT)
"""
import json
import sys

import body
import numpy as np

RHO, HELIUM = 1.20, 0.18
R36 = 36 * 0.0254 / 2 / 1.3110
PUSH = np.array([0.0005, 0.001, 0.003])
ADDED = np.array([0.91, 0.35, 0.35])
CDA_36 = np.array([0.15, 0.09, 0.06])
TORQUE_36 = np.array([0.0001, 0.0003, 0.00105])
SPIN_CD = np.array([1.2, 0.8, 0.6])
SPIN_WEIGHT_36 = ((0.001, 4), (0.003, 2), (0.001, 5), (0.002, 5))
MEASURED_LIFT = (28, 2, 52.3)


def liters_and_foil(inches):
    flat = inches * 0.0254 / 2
    return 2.7458 * (flat / 1.3110) ** 3 * 1000, 2 * np.pi * flat ** 2


def foil_fit(inches, count, grams):
    liters, foil = liters_and_foil(inches)
    return ((RHO - HELIUM) * liters - grams / count) / foil


SKIN_G_M2 = np.array([40, foil_fit(*MEASURED_LIFT), 30])


def two(x):
    return float(f"{x:.2g}")


def numbers(inches, count, layout):
    flat = inches * 0.0254 / 2
    radius = flat / 1.3110
    grow = radius / R36
    liters = 2.7458 * radius ** 3 * 1000
    one = RHO * liters / 1000 * (1 + ADDED)
    mass = count * one
    shift = np.array(body.offsets(radius, count, layout))
    edge = CDA_36 * grow ** 2
    front = edge * (count if layout == "stacked" else 1)
    torque = TORQUE_36 * grow
    spin_drag = count * 4 / 15 * RHO * SPIN_CD * radius ** 5 + 0.5 * RHO * edge * (np.abs(shift) ** 3).sum()
    turn = np.sqrt(torque / spin_drag)
    spin_weight = count * sum(w * grow ** p for w, p in SPIN_WEIGHT_36) + one * (shift ** 2).sum()
    worked = {"thrust": ("m_s2", PUSH / mass),
              "drag": ("per_m", 0.5 * RHO * front / mass),
              "top_speed": ("m_s", np.sqrt(PUSH / (0.5 * RHO * front))),
              "turn_rate": ("rad_s", turn),
              "spin_up": ("s", spin_weight * turn / torque),
              "lift": ("g", count * ((RHO - HELIUM) * liters - 2 * np.pi * flat ** 2 * SKIN_G_M2))}
    out = {"moving_mass_kg": two(mass[1])}
    for name, (unit, (slow, middle, fast)) in worked.items():
        out[f"{name}_{unit}"] = two(middle)
        out[f"{name}_range_{unit}"] = sorted([two(slow), two(fast)])
    return out


if __name__ == "__main__":
    print(json.dumps(numbers(float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]), indent=1))
