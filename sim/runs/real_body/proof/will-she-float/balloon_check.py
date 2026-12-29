import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import balloon

for inches in (28, 36):
    liters, foil = balloon.liters_and_foil(inches)
    print(f"{inches} inch: {liters:.2f} L, helium lifts {(balloon.RHO - balloon.HELIUM) * liters:.2f} g, foil {foil:.4f} m^2")
print(f"foil that fits 2 x 28 inch = 52.3 g: {balloon.foil_fit(28, 2, 52.3):.2f} g/m^2")
for args in ((28, 2, "side_by_side"), (36, 1, "side_by_side")):
    print(*args, balloon.numbers(*args))
