"""Scores a brain on the saved exam trips. python score.py never forward map calm_1 [--homes score_0.71] [--air 0.0] [--body share=0.35 rest=5] [--shape seal]"""

import argparse
import math

import numpy as np
import torch

from bodies import CARD, FORWARD, HERE, IDLE, LEFT, RIGHT, SHAPES, Crew, told_body
from brain import Net

STILL = {"never": IDLE, "forward": FORWARD}
PILOTS = (*STILL, "map")
EXAMS = {"round": "score_0.71", "seal": "score_0.80", "pup": "score_0.80"}


def map_pilot(crew):
    """Knows the whole map: aims at a spot on the way to the next room, and allows for how far she goes on turning."""
    off = torch.atan2(crew.told[:, 12], crew.told[:, 11]) + crew.now.spin * 5
    return torch.where(off.abs() < 0.3, FORWARD, torch.where(off > 0, LEFT, RIGHT))


@torch.no_grad()
def trips(name, homes, roll=0, shape="round", **fixed):
    """Rooms and hard hits of every trip. roll picks the sensor's dice, the trips stay the same.
    A trip where the long seal fits no way round isn't a number, and it's the same ones for every brain."""
    crew = Crew(homes, 1200, roll, shape=shape, **fixed)
    crew.sit_exam()
    left_out = torch.where(crew.out.over > 0, torch.nan, 0.0)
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
    return (rooms + left_out).cpu().numpy(), (hits + left_out).cpu().numpy()


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("names", nargs="+")
    ask.add_argument("--homes", help="score_0.71 for the round body, and the same homes with 0.80 m doors for the long ones")
    ask.add_argument("--air", type=float, default=0.0)
    ask.add_argument("--body", nargs="*", default=[], help="name=value from body.json, the same for every trip")
    ask.add_argument("--shape", choices=SHAPES, default="round")
    said = ask.parse_args()
    for name in said.names:
        rooms, hits = trips(name, said.homes or EXAMS[said.shape], shape=said.shape, **{"air": said.air} | told_body(said.body))
        started = np.isfinite(rooms)
        off = np.where(started, rooms - rooms[started].mean(), 0).reshape(400, 3).sum(1)
        reach = 1.96 * math.sqrt(400 / 399 * (off**2).sum()) / started.sum()
        print(
            f"{name:9s} air {said.air:.2f} rooms {rooms[started].mean():.3f} +-{reach:.3f} hard hits {hits[started].sum():.0f} in {started.sum()}"
        )
