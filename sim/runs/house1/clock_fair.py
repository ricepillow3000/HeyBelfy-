import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split import E, homes, houses
from clock_why import CRUISE, walk_left

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    for level in map(int, os.environ.get("LEVELS", "9,10").split(",")):
        rows = []
        for s in houses(n):
            h = homes.make_home(s, level)
            room = np.array(h["size"])
            clock = round(E.MAX_STEPS * E.BAR_SPEED / E.MAX_SPEED * E.room_scale(room))
            walk = walk_left(E.path_distance_map(np.array(h["nest"]), homes.boxes(h), room), np.array(h["start"]))
            rows.append((s, clock, walk, clock * CRUISE / walk, len(h["rooms"]), room.prod()))
            print(f"home seed={s} level={level} clock={clock} walk={walk:.2f}m cruise={walk / CRUISE:.0f} clock/cruise={rows[-1][3]:.2f}", flush=True)
        clock, walk, ratio, rooms, area = (np.array(c, float) for c in list(zip(*rows))[1:])
        q = lambda a: "/".join(f"{v:.2f}" for v in np.percentile(a, [0, 10, 50, 90, 100]))
        print(f"level {level}: homes {len(rows)}, clock steps min/p10/p50/p90/max {q(clock)}, shortest walk m {q(walk)}, "
              f"clock/cruise {q(ratio)}, rooms+hall {q(rooms)}, box m2 {q(area)}", flush=True)
