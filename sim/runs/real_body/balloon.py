"""The size-based body numbers for a round foil balloon, scaled from sim/runs/physics/physics_facts.md's 36 inch working.
Run: python balloon.py 28   prints what body.json should hold for a 28 inch balloon.

Every number is worked three ways, slow end, middle and fast end, and the middle goes in body.json's value:
  size (math 1): radius = flat radius / 1.3110, air pushed aside = 1.20 x 2.7458 x radius^3
  moving mass (math 2): that air plus 35% dragged along going edge first, 91% face first (the slow end)
  push (math 3): the same 4 flaps at any size, 0.5, 1 and 3 mN
  drag (math 5): Cd x A of 0.15 (face first), 0.09 and 0.06 m^2 (RGBlimp) at 36 inch, grown with front area
  turning (math 7): lever 0.3 m and turning push 0.1, 0.3 and 1.05 mN m at 36 inch, grown with size; spin drag
      4/15 x 1.20 x Cd x radius^5 with Cd 1.2, 0.8 and 0.6; spin weight 0.007 kg m^2 at 36 inch, from skin (grows with
      size^4), parts near the edge (size^2, the same parts), helium and dragged air (size^5)
  lift (parts-and-weight.md): 1.02 g a liter of helium, minus two flat foil circles at 40, 35 and 30 g a square meter
"""
import json
import sys

import numpy as np

RHO, HELIUM = 1.20, 0.18
R36 = 36 * 0.0254 / 2 / 1.3110
PUSH = np.array([0.0005, 0.001, 0.003])
ADDED = np.array([0.91, 0.35, 0.35])
CDA_36 = np.array([0.15, 0.09, 0.06])
TORQUE_36 = np.array([0.0001, 0.0003, 0.00105])
SPIN_CD = np.array([1.2, 0.8, 0.6])
SPIN_WEIGHT_36 = ((0.001, 4), (0.003, 2), (0.001, 5), (0.002, 5))
SKIN_G_M2 = np.array([40, 35, 30])


def two(x):
    return float(f"{x:.2g}")


def numbers(inches):
    flat = inches * 0.0254 / 2
    radius = flat / 1.3110
    grow = radius / R36
    liters = 2.7458 * radius ** 3 * 1000
    mass = RHO * liters / 1000 * (1 + ADDED)
    torque = TORQUE_36 * grow
    turn = np.sqrt(torque / (4 / 15 * RHO * SPIN_CD * radius ** 5))
    worked = {"thrust": ("m_s2", PUSH / mass),
              "drag": ("per_m", 0.5 * RHO * CDA_36 * grow ** 2 / mass),
              "top_speed": ("m_s", np.sqrt(PUSH / (0.5 * RHO * CDA_36 * grow ** 2))),
              "turn_rate": ("rad_s", turn),
              "spin_up": ("s", sum(w * grow ** p for w, p in SPIN_WEIGHT_36) * turn / torque),
              "lift": ("g", (RHO - HELIUM) * liters - 2 * np.pi * flat ** 2 * SKIN_G_M2)}
    out = {"moving_mass_kg": two(mass[1])}
    for name, (unit, (slow, middle, fast)) in worked.items():
        out[f"{name}_{unit}"] = two(middle)
        out[f"{name}_range_{unit}"] = sorted([two(slow), two(fast)])
    return out


if __name__ == "__main__":
    print(json.dumps(numbers(float(sys.argv[1])), indent=1))
