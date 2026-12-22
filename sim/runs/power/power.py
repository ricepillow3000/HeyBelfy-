"""How long Belfy's battery lasts. Where each number comes from: flight_time.md next to this file.

Run: python power.py                       the table and the three headline times
     python power.py forward forward idle   any moves, by name or sim number (0 idle .. 4 right), one per 0.1 s step
     python power.py --trip [SEED]          fly one short sim trip with the real brain and price its moves
"""
import pathlib
import sys
from collections import Counter

STEP_S = 0.1
USABLE_MAH = 340
BOOST = 5.2 / (3.7 * 0.88)
PICO_WIFI_MA = 70
SENSORS_MA = 27
SERVO_MA = {"rest": 5.3, "flap": 70, "full": 95, "stuck": 433}
SIM_MOVES = ("idle", "forward", "back", "left", "right")
MOVES = {"idle": "rest", "forward": "flap", "back": "flap", "left": "flap", "right": "flap", "all-out": "full", "stuck": "stuck"}


def battery_ma(move):
    name = SIM_MOVES[move] if isinstance(move, int) else move
    return PICO_WIFI_MA + SENSORS_MA + 4 * SERVO_MA[MOVES[name]] * BOOST


def trip(moves):
    used = sum(battery_ma(m) for m in moves) * STEP_S / 3600
    draw = used / (len(moves) * STEP_S / 3600)
    return round(used, 3), round(max(USABLE_MAH - used, 0) / draw * 60, 1)


def full_battery_minutes(move):
    return round(USABLE_MAH / battery_ma(move) * 60, 1)


def sim_trip(seed=0):
    repo = pathlib.Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / "robot"), str(repo / "sim" / "python")]
    from belfy_env import BlankRoomEnv
    from brain import Brain

    env, brain = BlankRoomEnv(n_boxes=3), Brain(repo / "sim" / "godot" / "brain" / "belfy_brain.json")
    look, _ = env.reset(seed=seed)
    moves, done = [], False
    while not done:
        move = brain.pick(brain.observe(look))
        look, _, landed, late, _ = env.step(move)
        moves.append(move)
        done = landed or late
    return moves, landed


def main(argv):
    if not argv:
        for name in MOVES:
            print(f"{name:8} {battery_ma(name):6.0f} mA   {full_battery_minutes(name):6.1f} min on a full battery")
        return
    if argv[0] == "--trip":
        moves, landed = sim_trip(int(argv[1]) if len(argv) > 1 else 0)
        mix = Counter(SIM_MOVES[m] for m in moves)
        print(f"sim trip: {len(moves)} steps ({len(moves) * STEP_S:.1f} s), landed: {landed}, moves: {dict(mix)}")
    else:
        moves = [int(m) if m.isdigit() else m for m in argv]
    used, left = trip(moves)
    print(f"used {used} mAh in {len(moves) * STEP_S:.1f} s, {left} minutes left if she keeps flying like this")


if __name__ == "__main__":
    main(sys.argv[1:])
