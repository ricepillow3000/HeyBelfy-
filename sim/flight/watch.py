"""Shows a brain learning from nothing, on one page. python watch.py blank 1 2 3, after practise.py kept each one at its --marks."""

import json
import sys

import numpy as np
import torch
from bodies import CARD, HERE, Crew
from brain import Net
from score import trips

R, CELL, SHOWN, EVERY = 0.271, 0.1, 6, 500


@torch.no_grad()
def fly(name):
    """The 1,200 saved trips in still air: rooms, hard hits, the share of open floor she passed over, and her paths."""
    crew = Crew("score_0.71", 1200, 0, air=0.0)
    crew.sit_exam()
    net, memory, path = Net().load(HERE / f"p_{name}.json").to(CARD), Net.blank(crew.n), []
    rooms, hits = torch.zeros(crew.n, device=CARD), torch.zeros(crew.n, device=CARD)
    for _ in range(EVERY):
        path.append(torch.stack([crew.now.x, crew.now.y, rooms], 1).clone())
        will, memory = net.think(crew.looks, memory)
        crew.fly(will.argmax(1))
        rooms += crew.out.news
        hits += crew.out.hits
    path = torch.stack(path, 1)
    return rooms.cpu().numpy(), hits.cpu().numpy(), floor(crew.home, path[..., :2]), path[:SHOWN].cpu().numpy()


def floor(homes, path):
    shares = []
    for home, (wide, deep, *_, many), way in zip(homes, homes[:, :5].tolist(), path, strict=True):
        x, y = (torch.arange(CELL / 2, end, CELL, device=CARD) for end in (wide, deep))
        spots, box = torch.cartesian_prod(x, y), home[7 : 7 + 4 * int(many)].reshape(-1, 4)
        free = ~((spots[:, None] > box[:, :2]) & (spots[:, None] < box[:, 2:])).all(2).any(1)
        shares.append(((torch.cdist(spots, way).min(1).values < R) & free).sum() / free.sum())
    return torch.stack(shares).cpu().numpy()


def main(name, *seeds):
    lines, paths = [], []
    for seed in seeds:
        kept = sorted(HERE.glob(f"p_{name}_{seed}_at*.json"), key=lambda p: float(p.stem.split("_at")[1]))
        steps = []
        for file in [*kept, HERE / f"p_{name}_{seed}.json"]:
            note = json.loads(file.read_text())["note"]
            if note["start"] != "blank":
                raise SystemExit(f"{file.name} started from {note['start']}, and this page is for brains that start from nothing")
            rooms, hits, share, way = fly(file.stem[2:])
            steps.append({"moves": note["moves"], "seconds": note["seconds"], "rooms": float(rooms.mean()), "hits": float(hits.mean()), "floor": float(share.mean())})
            print(seed, steps[-1], flush=True)
            if seed == seeds[0]:
                paths.append({"rooms": rooms[:SHOWN].tolist(), "floor": share[:SHOWN].tolist(), "way": np.round(way, 2).tolist()})
        lines.append(steps)
    homes = np.load(HERE / "homes_score_0.71.npz")["home"][:SHOWN]
    maps = [{"size": h[:2].tolist(), "rooms": int(h[6]), "boxes": h[7 : 7 + 4 * int(h[4])].reshape(-1, 4).tolist()} for h in homes]
    rulers = {pilot: float(trips(pilot, "score_0.71", air=0.0)[0].mean()) for pilot in ("forward", "map")}
    data = {"lines": lines, "paths": paths, "homes": maps, "rulers": rulers, "radius": R}
    page = (HERE / "watch.html").read_text(encoding="utf-8").replace("FLIGHTS", json.dumps(data))
    (HERE / "scores").mkdir(exist_ok=True)
    (HERE / "scores" / f"{name}.html").write_text(page, encoding="utf-8")
    print(HERE / "scores" / f"{name}.html", rulers)


if __name__ == "__main__":
    main(*sys.argv[1:])
