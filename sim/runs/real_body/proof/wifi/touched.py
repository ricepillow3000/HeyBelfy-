import json, sys
for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path)]
    seen = {}
    for r in rows:
        if r["pilot"] == "wander then stop":
            k = (r["sensors"], r["trouble"])
            seen.setdefault(k, [0, 0])
            seen[k][0] += r["closest_m"] <= 0
            seen[k][1] += 1
    print(path)
    for k, (t, n) in seen.items():
        print(" ", k, f"touched {t}/{n}")
