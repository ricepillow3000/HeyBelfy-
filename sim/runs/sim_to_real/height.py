"""How far does one 36 inch foil balloon drift up or down? Grams, meters, seconds, and up is plus. Results: HEIGHT.md.

sim/.venv/Scripts/python.exe sim/runs/sim_to_real/height.py prints every table in about 20 seconds.
"""
import math
import random

G, ROOM_K, AIR, DT = 9.81, 295, 1.2, 0.01
RADIUS = 0.349
FACE = math.pi * RADIUS**2
MOVING, SLOW_LINE = 0.267, 0.048
FLAP_PUSH = {0.6: (0.60, 0.34, 0.08, -0.19), 1.0: (1.57, 1.16, 0.74, 0.32)}


def liters(inches):
    return 2.7458 * (inches * 0.0254 / 2 / 1.3110) ** 3 * 1000


def per_degree(size):
    return AIR * size / ROOM_K


def per_hpa(size):
    return size * 0.02896 / (8.314 * ROOM_K) * 100


def per_gram_of_water(size):
    return size / 1000 * (28.96 / 18.02 - 1)


def per_percent_helium(size, slack):
    helium = 0.0040026 * 101325 / (8.314 * ROOM_K)
    return ((AIR if slack else 0) - helium) * size / 100


def drag(v, how):
    return SLOW_LINE * v if how == "line" else 0.5 * AIR * how * FACE * abs(v) * v


def steady(grams, how):
    force = grams / 1000 * G
    return force / SLOW_LINE if how == "line" else math.sqrt(force / (0.5 * AIR * how * FACE))


def fly(light, seconds, z=1.0, how=0.5, layer=0.0, wire=0.0, long=0.0, top=2.0, air=None, fan=None, change=None):
    """Her belly's height every 0.01 s. light: grams of extra lift. layer: C warmer each meter up. wire: grams a meter hanging from her belly, long meters of it."""
    v, start, path = 0.0, z, []
    for i in range(round(seconds / DT)):
        t = i * DT
        up = light - per_degree(liters(36)) * layer * (z - start) - wire * min(z, long)
        up += (fan(t, z) if fan else 0) + (change(t) if change else 0)
        v += (up / 1000 * G - drag(v - (air(t) if air else 0), how)) / MOVING * DT
        z += v * DT
        if not 0 < z < top:
            z, v = min(max(z, 0), top), 0.0
        path.append(z)
    return path


def when(path, off, start=1.0):
    return next((i * DT for i, z in enumerate(path) if abs(z - start) >= off), math.inf)


def push(v, power):
    """The flaps' push in mN, read off flight.push on john/real-flight (2dfd04e) at 0, 2, 4 and 6 cm/s."""
    at = v / 0.02
    part = min(int(at), 2)
    low, high = FLAP_PUSH[power][part:part + 2]
    return low + (high - low) * (at - part)


def glide(power, rub, how):
    """Steady speed ahead when a wire rubs on the floor with rub mN."""
    slow, fast = 0.0, 0.1
    for _ in range(30):
        mid = (slow + fast) / 2
        held = rub + (12.5 * mid if how == "line" else 1000 * 0.5 * AIR * 0.09 * mid**2)
        slow, fast = (mid, fast) if push(mid, power) > held else (slow, mid)
    return slow


def small_fan(seed):
    """Ten looks a second from a sensor pointing down, 2 cm off, and a fan that can only push up, 0 to 2 g."""
    dice, now = random.Random(seed), {"next": 0.0, "grams": 0.6, "z": 1.0, "v": 0.0, "slow": 0.0}

    def fan(t, z):
        if t >= now["next"]:
            now["next"] += 0.1
            guess = now["z"] + 0.1 * now["v"]
            miss = z + dice.gauss(0, 0.02) - guess
            now["z"], now["v"] = guess + 0.2 * miss, now["v"] + 0.1 * miss
            now["slow"] += 0.1 * (1 - now["z"])
            now["grams"] = min(max(0.6 + 5 * (1 - now["z"]) - 12 * now["v"] + 0.3 * now["slow"], 0), 2)
        return now["grams"]
    return fan


def main():
    for inches in (36, 28):
        size = liters(inches)
        print(f"{inches} inch, {size:.0f} liters: 1 C {per_degree(size):.2f} g, 1 hPa {per_hpa(size):.3f} g, 1 g/m3 of water {per_gram_of_water(size):.3f} g, "
              f"1% helium gone {per_percent_helium(size, True):.2f} g heavier when slack, {-per_percent_helium(size, False):.2f} g lighter when tight")
    print("\ngrams off, drag, steady cm/s, seconds to 20 cm, seconds to 1 m")
    for grams in (0.01, 0.05, 0.1, 0.3):
        for how in ("line", 0.5, 1.2):
            path = fly(-grams, 400, how=how)
            print(f"{grams:5} {how!s:>5} {100 * steady(grams, how):6.1f} {when(path, 0.2):6.0f} {when(path, 0.999):6.0f}")
    print("\nwhere she ends after 10 minutes, m from her start, when the air is warmer up high")
    for layer in (0, 0.3, 0.65):
        print(layer, {grams: round(fly(grams, 600, layer=layer)[-1] - 1, 2) for grams in (0.05, 0.1, 0.3)})
    print("\nheight in m with a 1.1 g/m wire, after her lift changes over 10 minutes")
    for extra in (0.1, 0.3, 1.0):
        ends = {grams: round(fly(1.1, 1500, wire=1.1, long=1 + extra, change=lambda t, g=grams: g * min(t / 600, 1))[-1], 2) for grams in (-0.3, -0.1, 0.1, 0.25, 0.5, 0.9)}
        print(f"{100 * extra:.0f} cm on the floor", ends)
    print("\nspeed ahead in cm/s with grams of wire on the floor: line drag, square drag")
    for power in (0.6, 1.0):
        for slip in (0.2, 0.4, 0.6):
            print(power, slip, {grams: tuple(round(100 * glide(power, slip * grams * G, how), 1) for how in ("line", "square")) for grams in (0, 0.05, 0.11, 0.17, 0.33)})
    print("\nsmall fan and a sensor looking down, set 0.6 g heavy, after the first minute")
    for grams in (-0.5, 0, 0.5):
        path = fly(-0.6, 600, fan=small_fan(10000), change=lambda t, g=grams: g * min(t / 60, 1), air=lambda t: 0.03 * math.sin(t / 5))[6000:]
        print(f"lift changes {grams} g: {min(path):.2f} to {max(path):.2f} m")


if __name__ == "__main__":
    main()
