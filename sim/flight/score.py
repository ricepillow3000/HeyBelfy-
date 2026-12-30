"""Scores a brain on the saved exam trips. python score.py never forward map calm_1 [--homes score_0.71] [--air 0.0] [--body share=0.35 rest=5]"""

import argparse
import math

import torch

from bodies import CARD, FORWARD, HERE, IDLE, LEFT, RIGHT, Crew, told_body
from brain import Net

STILL = {"never": IDLE, "forward": FORWARD}
PILOTS = (*STILL, "map")


def map_pilot(crew):
    """Knows the whole map: aims at a spot on the way to the next room, and allows for how far she goes on turning."""
    off = torch.atan2(crew.told[:, 12], crew.told[:, 11]) + crew.now.spin * 5
    return torch.where(off.abs() < 0.3, FORWARD, torch.where(off > 0, LEFT, RIGHT))


@torch.no_grad()
def trips(name, homes, roll=0, **fixed):
    """Rooms and hard hits of every trip. roll picks the sensor's dice, the trips stay the same."""
    crew = Crew(homes, 1200, roll, **fixed)
    crew.sit_exam()
    net = None if name in PILOTS else Net().load(HERE / f"p_{name}.json").to(CARD)
    memory = Net.blank(crew.n)
    rooms, hits = torch.zeros(crew.n, device=CARD), torch.zeros(crew.n, device=CARD)
    for _ in range(int(crew.now.last_step.max()) // 12):
        if name in STILL:
            moves = torch.full((crew.n,), STILL[name], device=CARD)
        elif name == "map":
            moves = map_pilot(crew)
        else:
            will, memory = net.think(crew.looks, memory)
            moves = will.argmax(1)
        crew.fly(moves)
        rooms += crew.out.news
        hits += crew.out.hits
    return rooms.cpu().numpy(), hits.cpu().numpy()


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("names", nargs="+")
    ask.add_argument("--homes", default="score_0.71")
    ask.add_argument("--air", type=float, default=0.0)
    ask.add_argument("--body", nargs="*", default=[], help="name=value from body.json, the same for every trip")
    said = ask.parse_args()
    for name in said.names:
        rooms, hits = trips(name, said.homes, **{"air": said.air} | told_body(said.body))
        reach = 1.96 * rooms.reshape(400, 3).mean(1).std(ddof=1) / math.sqrt(400)
        print(
            f"{name:9s} air {said.air:.2f} rooms {rooms.mean():.3f} +-{reach:.3f} hard hits {hits.sum():.0f} in {len(rooms)}"
        )
