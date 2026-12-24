"""Should she hang flat like a frisbee or stand on edge like a coin? Every number is worked out (sources and results: FLIGHT.md).

python on_edge.py prints both ways side by side: how wide she is, how fast, and what a draft or 0.1 g does to her.
"""
import numpy as np
from flap_ideas import STARTS, TODAY
from flight import BELFY, DISPLACED, DT, FLAP_AT, HALF_THICK, RADIUS, fly

DOOR, LOW_PARTS = 0.71, 0.046
FLAT = BELFY


def standing():
    """The same Belfy turned on her edge. Her flaps sit on her two faces where the skin points 50 and 130 degrees from her nose,
    like today. Everything else, 46 g with the clay, goes on her bottom edge."""
    (edge, _, face), (tilt, _, wheel), (slow, _, fast) = BELFY["dragged"], BELFY["spin"], BELFY["spin_drag"]
    around = np.arctan2(HALF_THICK * np.sin(FLAP_AT), RADIUS * np.cos(FLAP_AT))
    return {**BELFY, "dragged": (edge, face, edge), "drag": (0.0125, 0.048, 0.0125), "spin": (tilt, wheel, tilt), "spin_drag": (slow, fast, slow),
            "below": LOW_PARTS * RADIUS / DISPLACED, "flaps_at": np.stack([RADIUS * np.cos(around), HALF_THICK * np.sin(around), 0 * around], -1)}


ON_EDGE = standing()


def wide(body, tucked=False, flap=TODAY):
    """Her full width in meters, with her flaps at their widest or tucked along her sides."""
    balloon = 2 * (RADIUS if body is FLAT else HALF_THICK)
    if tucked:
        return balloon
    way = FLAP_AT[:, None] + np.radians(np.arange(-flap.swing, flap.swing + 1))
    return max(balloon, 2 * np.abs(body["flaps_at"][:, 1:2] + (STARTS + flap.long) * np.sin(way)).max())


def fly_both():
    found = []
    for body in (FLAT, ON_EDGE):
        moved = fly(np.array([[1, 1], [1, 0.95], [-1, 1]]), 60, body)
        sunk, blown = fly(np.zeros((1, 2)), 30, body, heavy_g=0.1), fly(np.zeros((1, 2)), 10, body, wind=lambda t, p: np.array([[0, 0.05, 0]]))
        ahead, turned = ((moved[way][:, -1] - moved[way][:, -501]) / (500 * DT) for way in ("x", "heading"))
        found.append({"forward": ahead[0], "turning": turned[2], "sinks": -sunk["z"][0, -1], "blown": blown["y"][0, -1], "veers": np.degrees(moved["heading"][1, [1500, -1]])})
    return found


def main():
    long = TODAY._replace(long=0.20)
    print(f"door {DOOR} m")
    for name, body, got in zip(("flat", "on edge"), (FLAT, ON_EDGE), fly_both()):
        print(f"{name}: {wide(body):.2f} m wide flapping, {wide(body, flap=long):.2f} with 20 cm flaps, {wide(body, tucked=True):.2f} tucked. {100 * got['forward']:.1f} cm/s ahead, turns {got['turning']:.2f} rad/s, "
              f"0.1 g sinks {100 * got['sinks']:.0f} cm in 30 s, a 5 cm/s side draft moves her {100 * got['blown']:.0f} cm in 10 s, one side 5% weaker turns her {got['veers'][0]:.0f} then {got['veers'][1]:.0f} deg in 30 and 60 s")


if __name__ == "__main__":
    main()
