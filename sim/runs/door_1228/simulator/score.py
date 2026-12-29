import argparse
import time

import crew
import numpy as np
import pilots


def trips(town, name, air):
    n = len(town.size)
    flock = crew.Crew(town, n, 0, crew.W3._replace(air=(air, air)), light_seed=3)
    flock.begin(range(n), range(n), crew.WHOLE_HOUSE)
    who, flying = pilots.pilot(name, n), np.ones(n, bool)
    rooms, hits = np.zeros(n, int), np.zeros(n, int)
    while flying.any():
        flock.step(who.pick(flock))
        rooms += flock.news * flying
        hits += flock.hits * flying
        flying &= ~flock.over
    return rooms, hits


def main():
    ask = argparse.ArgumentParser(description="Flies pilots through the same homes and counts the new rooms they find.")
    ask.add_argument("pilots", nargs="+", help="map, never, forward or a file in brains, like calm_1")
    ask.add_argument("--air", type=float, nargs="+", default=[0.0], help="room air in m/s")
    ask.add_argument("--door", type=float, default=0.71, help="door width in m")
    ask.add_argument("--homes", type=int, default=400, help="2 to 400, 3 trips each")
    said = ask.parse_args()
    if not 1 < said.homes <= len(crew.SCORE_HOMES):
        ask.error("--homes goes from 2 to 400")
    town = crew.build_town(crew.SCORE_HOMES[:said.homes], (said.door,))
    for name in said.pilots:
        for air in said.air:
            began = time.time()
            rooms, hits = trips(town, name, air)
            by_home = rooms.reshape(said.homes, -1).mean(1)
            spread = 1.96 * by_home.std(ddof=1) / said.homes ** 0.5
            print(f"{name:8s} door {said.door:.2f} air {air:.2f} rooms {rooms.mean():.3f} +-{spread:.3f} hits {hits.sum()} in {len(rooms)} trips, {time.time() - began:.0f} s", flush=True)


if __name__ == "__main__":
    main()
