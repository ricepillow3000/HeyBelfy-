import csv, json, sys, time
from probe import D, flock, np, run, school
import torch
part = sys.argv[1]
t0 = time.time()
G = json.load(open("guess.json"))
def g95(x):
    h = np.asarray(x, float).reshape(-1, 3).mean(1)
    return f"{h.mean():+.3f} +-{1.96 * h.std(ddof=1) / len(h) ** .5:.3f}"
def share(r):
    m = r["moves"]; m = m[m >= 0]; return (np.bincount(m, minlength=5) / len(m) * 100).round(1)
def many(place, dice, p):
    got = {"forward": [], "guess": []}
    for d in dice:
        for n in got: got[n].append(run(place, school.Forward() if n == "forward" else school.Brain(G["layers"]), p, dice=d))
        print("set", d, "done", round(time.time() - t0), flush=True)
    R, H = ({n: np.array([r[k] for r in v]) for n, v in got.items()} for k in ("rooms", "hits"))
    print(f"power {p} sets {len(dice)}: forward {R['forward'].mean(1).round(3)} guess {R['guess'].mean(1).round(3)}")
    print(f"  forward {g95(R['forward'].mean(0))} guess {g95(R['guess'].mean(0))} GAP {g95((R['guess'] - R['forward']).mean(0))}")
    print(f"  hits forward {H['forward'].sum(1)} guess {H['guess'].sum(1)} gap a trip {g95((H['guess'] - H['forward']).mean(0))}  {time.time()-t0:.0f}s", flush=True)
    for lv in range(3): print(f"  level {7+lv}: forward {R['forward'][:, lv::3].mean():.2f} guess {R['guess'][:, lv::3].mean():.2f}")
if part == "old":
    print({k: np.shape(v) for k, v in G["layers"].items()}, {k: v for k, v in G["settings"].items() if k != "lessons"})
    L = {k: torch.tensor(v, dtype=torch.float64) for k, v in G["layers"].items()}
    cell = torch.nn.LSTMCell(128, 128).double(); cell.load_state_dict({k[5:]: v for k, v in L.items() if k.startswith("cell")})
    me, m, same = school.Brain(G["layers"]), None, 0; me.reset(50)
    for _ in range(100):
        s = np.random.default_rng(_).uniform(-1, 1, (50, 40))
        with torch.no_grad():
            eye = torch.tanh(torch.tensor(s) @ L["eye.weight"].T + L["eye.bias"]); m = cell(eye, m)
            same += ((torch.cat([eye, m[0]], 1) @ L["will.weight"].T + L["will.bias"]).argmax(1).numpy() == me.pick(s)).sum()
    print("numpy brain picks like a torch copy:", same, "of 5000")
    place = flock.town(range(47200, 47400), doors=(0.9,))
    csvs = {(r["player"], r["power"]): r for f in (D + "scores/look_rivals.csv", "guess_rows.csv") for r in csv.DictReader(open(f))}
    for p in (0.6, 1.0):
        rf, rg = csvs["forward", f"{p:g}"], csvs["nose_guess_0", f"{p:g}"]
        cf, cg = (np.array(list(map(int, r["rooms"]))) for r in (rf, rg))
        print(f"saved rows {p}: forward {g95(cf)} hits {rf['hits']}, guess {g95(cg)} hits {rg['hits']}, gap {g95(cg - cf)}, winds same {rf['wind'] == rg['wind']}")
        f, b = run(place, school.Forward(), p), run(place, school.Brain(G["layers"]), p)
        print("  reflown: same starts", (f["met"] == b["met"]).all(), "| trips like the saved rows: forward", (f["rooms"] == cf).sum(), "guess", (b["rooms"] == cg).sum(), "| hits", f["hits"].sum(), b["hits"].sum(), "in trips", (f["hits"] > 0).sum(), (b["hits"] > 0).sum(), "| moves %", share(b), flush=True)
    for p in (0.6, 1.0): many(place, range(101, 107), p)
else:
    place = flock.town([*range(47660, 47700), *range(47900, 48000)], doors=(0.9,))
    if part == "new":
        many(place, range(301, 307), 1.0)
    if part == "nose":
        def cols(c, v=None, mix=None):
            def go(s):
                s = s.copy(); s[:, c] = v if mix is None else s[mix.permutation(len(s))][:, c]; return s
            return go
        F, C, B = [0, 10, 20, 30], [2, 12, 22, 32], [9, 19, 29, 39]
        DID = [10 * k + j for k in range(4) for j in range(4, 9)]
        class NoMemory(school.Brain):
            def pick(self, seen): self.reset(len(seen)); return super().pick(seen)
        class Tape:
            def __init__(self, m): self.m = np.where(m < 0, 1, m)
            def reset(self, n): self.t = -1
            def pick(self, seen): self.t += 1; return self.m[min(self.t, len(self.m) - 1)]
        mix = np.random.default_rng(5)
        for p in (1.0, 0.6):
            got = {}
            for d in (401,):
                a = run(place, school.Brain(G["layers"]), p, dice=d)
                V = {"nose hidden": (school.Brain(G["layers"]), lambda s: cols(C + B, 0)(cols(F, 1.0)(s))), "nose scrambled": (school.Brain(G["layers"]), cols(F + C + B, mix=mix)),
                     "moves of another trip": (Tape(a["moves"][:, mix.permutation(len(a["rooms"]))]), None), "own moves hidden": (school.Brain(G["layers"]), cols(DID, 0)), "no memory": (NoMemory(G["layers"]), None), "always forward": (school.Forward(), None)}
                got.setdefault("as she is", []).append(a)
                for n, (who, ch) in V.items(): got.setdefault(n, []).append(run(place, who, p, change=ch, dice=d))
            base = np.mean([r["rooms"] for r in got["as she is"]], 0)
            for n, v in got.items():
                x = np.mean([r["rooms"] for r in v], 0)
                print(f"{p} {n:22s} rooms {g95(x)} as-is minus this {g95(base - x)} hits {[int(r['hits'].sum()) for r in v]} moves% {share(v[0])}")
            a = got["as she is"][0]; m, fr, on = a["moves"], a["front"], a["moves"] >= 0
            for lo, hi in ((0, .45), (.45, .9), (.9, 1.5), (1.5, 2.5), (2.5, 99)):
                q = on & (fr >= lo) & (fr < hi); print(f"   nose {lo}-{hi}: {q.sum()/on.sum():.0%} of looks, moves% {(np.bincount(m[q], minlength=5)/q.sum()*100).round(0)}")
            print(f"  {time.time()-t0:.0f}s", flush=True)
