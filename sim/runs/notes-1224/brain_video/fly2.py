"""Films brain 2 on one trip. Rule, set before looking: homes 47900 up, 3 levels each, normal power, first trip where she finds 2 new rooms. Every step is kept, and the trip must end like the simulator's own flight."""
import json, os, pathlib, sys
S = pathlib.Path(__file__).resolve().parent.parent
os.chdir(S / "door-check"); sys.path.insert(0, str(S / "door-check"))
from probe import flock, np, school
import fast, homes
G = json.load(open("guess.json"))
seeds = range(47900, 47912); built = [(s, l) for s in seeds for l in flock.LEVELS]
place = flock.town(seeds, doors=(0.9,)); n = len(built)
def crew_of():
    c = flock.Flock(place, n, 0, "front", 0.6, True, 0.0); c.begin(range(n), range(n), *school.TRIPS["whole house"]); c.rng = np.random.default_rng(1224); return c
def keep(rng, t, home, moves, now, drawn, draft, looks, been, ticks, whole, knobs, pay, over, news, hits):
    none, nobody = np.zeros((0, 2)), np.zeros(0, bool)
    for e in range(len(home)):
        h = home[e]; m = t.n_boxes[h]; weak = np.zeros(4 + m, bool); news[e] = hits[e] = 0
        for look in range(flock.HOLD):
            hard = fast.step(rng, moves[e, look], now[e], t.size[h], t.boxes[h, :m], none, nobody, drawn[e], draft[e], looks[e], knobs[e], weak, True)[1]
            draft[e, 1] += draft[e, 6] * flock.TICK; hits[e] += hard; ticks[e] += 1
            here = flock.whole_in(now[e, 0], now[e, 1], t.rects[h], t.rect_room[h], t.doors[h], flock.BODY_R)
            if here >= 0 and not been[e] >> here & 1: been[e] |= 1 << here; news[e] += 1
            logs[e].append((now[e, 0], now[e, 1], now[e, 4], now[e, 8], float(hard), now[e, 16], float(moves[e, look])))
        over[e] = ticks[e] >= whole[e] or been[e] == (1 << t.n_rooms[h]) - 1
def trip(step):
    c, b = crew_of(), school.Brain(G["layers"]); b.reset(n); first = c.now.copy(); fly_on = np.ones(n, bool); rooms = np.zeros(n, int); hits = np.zeros(n, int); end = np.zeros((n, 18)); decisions = np.zeros(n, int)
    was, flock.fly = flock.fly, step
    while fly_on.any():
        c.step(b.pick(c.looks.copy().clip(-5, 5))); rooms += c.news * fly_on; hits += c.hits * fly_on; decisions += fly_on
        done = fly_on & c.over; end[done] = c.now[done]; fly_on &= ~c.over
    flock.fly = was
    return first, rooms, hits, end, decisions
logs = [[] for _ in range(n)]
a = trip(flock.fly); b = trip(keep)
assert all(np.array_equal(x, y) for x, y in zip(a, b)), "my kept flight isn't the simulator's flight"
print("all", n, "trips end the same, number for number. New rooms:", a[1].tolist(), "hits", a[2].tolist())
e = int(np.argmax(a[1] >= 2)); assert a[1][e] >= 2
steps = a[4][e] * flock.HOLD; f0 = a[0][e]
log = np.vstack([(f0[0], f0[1], f0[4], f0[8], 0, f0[16], 0), logs[e][:steps]])
log[:, 5] = np.minimum(log[:, 5], flock.MAX_M); log[1:, 5] = np.where(log[1:, 5] <= 0, flock.MAX_M, log[1:, 5])
H = flock.narrow(homes.make_home(*built[e]), 0.9); rects, names = flock.rooms_of(H)
rooms = [[list(map(float, r)) for r, k in zip(rects, names) if k == q] for q in range(names.max() + 1)]
old = json.loads(np.load(S / "simple_video/trip.npz")["about"].item())
about = {"home": {"size": list(map(float, H["size"])), "rooms": rooms, "doors": [list(map(float, d)) for d in H["doors"] if d[2] > 0], "boxes": [list(map(float, x)) for x in homes.boxes(H)], "radius": float(flock.BODY_R), "furniture": [{"rect": list(map(float, q["rect"] if isinstance(q, dict) else q))} for q in H["furniture"]]},
         "tick_s": flock.TICK, "max_m": float(flock.MAX_M), "half_deg": old["half_deg"], "seed": built[e][0], "pilot": "brain 2"}
np.savez_compressed(S / "brain_video/trip.npz", log=log, about=json.dumps(about))
turn = np.diff(np.unwrap(log[:, 2])); mv = log[1:, 6]
print("home", built[e], "size", H["size"], "rooms", len(rooms), "new", a[1][e], "minutes", round((len(log) - 1) * flock.TICK / 60, 2), "moves %", (np.bincount(mv.astype(int), minlength=5) / len(mv) * 100).round(1), "turn when left/right", turn[mv == 3].mean() if (mv == 3).any() else None, turn[mv == 4].mean() if (mv == 4).any() else None)
