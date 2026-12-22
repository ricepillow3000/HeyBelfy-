"""Pair two scored runs on the same houses, one with people and one without, house by house.
Run: python pair_up.py WITH_PEOPLE.txt WITHOUT_PEOPLE.txt"""
import re, sys

TRIP = re.compile(r"^trip seed=(\d+) end=(\S+)( .*touch=(\d+))?")


def ends(path):
    found = {}
    for line in open(path, encoding="utf-8"):
        m = TRIP.match(line)
        if m:
            found[int(m[1])] = (m[2], int(m[4] or 0))
    return found


def pairs(with_people, without):
    a, b = ends(with_people), ends(without)
    out = {"landed both": [], "lost with people": [], "won with people": [], "missed both": []}
    for seed in sorted(a.keys() & b.keys()):
        key = {(True, True): "landed both", (False, True): "lost with people", (True, False): "won with people", (False, False): "missed both"}
        out[key[a[seed][0] == "landed", b[seed][0] == "landed"]].append(seed)
    return out


def touched(with_people, seeds):
    a = ends(with_people)
    return [s for s in seeds if a[s][1] > 0]


if __name__ == "__main__":
    for name, seeds in pairs(sys.argv[1], sys.argv[2]).items():
        print(f"{name}: {len(seeds)} houses, {len(touched(sys.argv[1], seeds))} of them touched a person with people in: {seeds}")
