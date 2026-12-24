"""Writes copies of school.py that differ only in the lines below, and never touches school.py. old is school.py as it is, quick learns faster, card flies on the card, card_quick does both."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
old = (HERE.parent / "school.py").read_text(encoding="utf-8")
QUICK = [
("import flock\nimport numpy", "import card_practice\nimport flock\nimport numpy"),
("net.look_back(seen[:, part]", "card_practice.look_back(net, seen[:, part]"),
]
CARD = [
("import flock\nimport numpy", "import card_flock\nimport flock\nimport numpy"),
("else crew.looks.copy()), told", "else crew.looks), told"),
('''    crew, net = flock.Flock(place, n, seed, SENSES[senses][0]), Net''', '''    crew, net = card_flock.Flock(place, n, seed, SENSES[senses][0]), Net'''),
('''    stage, since, passed, which = 0, 0, [], np.zeros(n, int)

    def begin(who):
        which[who] = np.where(dice.random(len(who)) < 0.25, dice.integers(0, stage + 1, len(who)), stage)
        for e in who:
            crew.begin([e], [dice.integers(len(place.size))], *LESSONS[which[e]])

    begin(np.arange(n))
    crew.ticks[:] = dice.integers(0, crew.whole)
    counted = np.zeros(n, bool)
''', '''    stage, since, passed, which = 0, 0, [], torch.zeros(n, dtype=torch.int64, device=device)
    lessons = torch.tensor(LESSONS, dtype=torch.float64, device=device)

    def begin(who):
        again = torch.where(torch.rand(n, device=device) < 0.25, torch.randint(stage + 1, (n,), device=device), stage)
        which[:] = torch.where(who, again, which)
        crew.begin(who, torch.randint(len(place.size), (n,), device=device), *lessons[which].T)

    begin(torch.ones(n, dtype=torch.bool, device=device))
    crew.ticks[:] = (torch.rand(n, device=device) * crew.whole).long()
    counted = torch.zeros(n, dtype=torch.bool, device=device)
'''),
("    got, began, told_when, decisions = np.zeros(n), ", "    got, began, told_when, decisions = torch.zeros(n, device=device), "),
("        start, rows = [m.clone() for m in memory], []\n", "        start, rows, ended = [m.clone() for m in memory], [], []\n"),
("wall.pick(crew.looks), device", "wall.pick(crew.looks.cpu().numpy()), device"),
("crew.step(move.cpu().numpy())", "crew.step(move)"),
("over = crew.over.copy()", "over = crew.over.clone()"),
('''            fresh, done = rows[-1][-1], np.flatnonzero(over)
            passed += (got[done[(which[done] == stage) & counted[done]]] > 0).tolist()
            got[done], counted[done] = 0, True
            begin(done)
            wall.forget(done)
''', '''            fresh = rows[-1][-1]
            ended.append(torch.where(over & (which == stage) & counted, got > 0, torch.nan))
            got[over], counted[over] = 0, True
            begin(over)
            if pull():
                wall.forget(over.cpu().numpy())
        ended = torch.stack(ended).cpu().numpy()
        passed += (ended[ended == ended] > 0).tolist()
'''),
]
for name, switch in {"old": [], "quick": QUICK, "card": CARD, "card_quick": [*CARD, *QUICK]}.items():
    new = old
    for a, b in switch:
        assert new.count(a) == 1, a
        new = new.replace(a, b)
    (HERE / f"school_{name}.py").write_text(new, encoding="utf-8")
