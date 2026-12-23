import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import score

BEDROOM, HALL, HALL_END, GUEST = [0, 0, 4, 4], [4.1, 0, 5, 2], [4.1, 2, 5, 4], [5.1, 0, 9, 4]


def test_rooms_visited_counts_each_room_her_middle_was_in_once():
    rooms = [BEDROOM, HALL, GUEST, HALL_END]
    assert score.rooms_visited(rooms, [(1, 1), (2, 1), (3.9, 1)]) == 1
    assert score.rooms_visited(rooms, [(3.9, 1), (4.05, 1)]) == 1
    assert score.rooms_visited(rooms, [(3.9, 1), (4.05, 1), (4.5, 1)]) == 2
    assert score.rooms_visited(rooms, [(4.5, 1), (4.5, 3)]) == 1
    assert score.rooms_visited(rooms, [(3.9, 1), (4.5, 1), (4.5, 3), (6, 1), (3.9, 1)]) == 3


def test_a_trip_in_a_one_room_house_visits_one_room():
    home = score.pool([10_200], [0])[0]
    floor, hits, flaps, rooms = score.trip(home, lambda obs, rng: E.IDLE, False, {"air": 0.05})
    assert floor > 0 and flaps == 0 and rooms == 1


def test_the_practice_scoreboard_shows_five_players_in_two_drafts():
    run = subprocess.run([sys.executable, str(HERE / "score.py"), "practice", "judged", "drafty"], capture_output=True, text=True, timeout=300,
                         env={**score.os.environ, "HOUSES": "1", "LEVELS": "0"}, stdin=subprocess.DEVNULL)
    assert run.returncode == 0, run.stderr
    for draft in ("0.05", "0.10"):
        for player in ("brain", "rule", "random", "always_forward", "idle"):
            assert any(f"{draft} m/s draft L0 {player}: 1 trips" in line and "rooms visited 1.00" in line for line in run.stdout.splitlines()), (draft, player)
