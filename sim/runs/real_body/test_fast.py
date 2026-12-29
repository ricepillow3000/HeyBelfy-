"""Does fast.py fly like the normal sim? Run: python test_fast.py 300   (300 random trips with no gap, with each gap and with all of them, then the same like the chip, every position of every look checked)"""
import json
import math
import pathlib
import sys
import tempfile

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parent / "sim_to_real")]

import belfy_env as E
import fast
import home_air
import sensor
from fast import GAPS, TOP_AIR, FastEnv, Trouble
from lidar import lidar
from real_body import BODY, BODY_R, Firmware, RealBodyEnv, chip, pool, row

EYES = {"front only": {"left_present": False}, "both": {"left_present": True}, "none": {"front_present": False, "left_present": False}}


def random_body(rng):
    stop = rng.uniform(200, 700)
    return {"left_present": bool(rng.random() < 0.7), "front_present": bool(rng.random() < 0.9), "sensor2_left_deg": rng.uniform(1, 120),
            "balloon_diameter_in": rng.uniform(24, 38), "sensor_max_m": rng.uniform(1, 4), "sensor_noise_m": rng.uniform(0, 0.05),
            "sensor_dropout": rng.uniform(0, 0.3), "stop_mm": stop, "slow_mm": stop + rng.uniform(50, 600), "escape_ms": rng.uniform(300, 2500),
            "default_power": rng.uniform(0.3, 1), "escape_power": rng.uniform(0.3, 1), "escape_turn": rng.uniform(0, 1), "slow_share": rng.uniform(0.1, 1),
            "slow_turn": rng.uniform(0, 1), "ramp_per_s": rng.uniform(0.5, 5), "thrust_m_s2": rng.uniform(0.002, 0.03), "drag_per_m": rng.uniform(0.19, 0.34),
            "turn_rate_rad_s": rng.uniform(0.22, 1), "spin_up_s": rng.uniform(6.9, 16)}


def body_file(folder, **values):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    for key, value in values.items():
        raw[key]["value"] = value
    path = pathlib.Path(folder) / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


class Normal(RealBodyEnv):
    contacts, trouble = 0, Trouble()

    def _fly(self, power):
        hit = super()._fly(power * [self.trouble.left_push, self.trouble.right_push])
        self.contacts += hit > 0
        return hit

    def _read(self):
        held, quiet, t = getattr(self, "read", None), self.quiet, self.trouble
        read = super()._read()
        if self.fitted[0] and self.clock >= t.freeze_at_s and (self.clock - t.freeze_at_s) % t.freeze_every_s < t.freeze_for_s:
            read[0] = self.close[0] = held[0]
            self.quiet = quiet + 1
        return read

    def _look(self):
        seen = super()._look()
        if self.trouble.broken:
            seen = np.where(self.fitted & (self.np_random.random(2) < self.trouble.broken), 0.0, seen)
        return np.where(seen > self.trouble.sees_m, 9.999, seen)


def same_flight(folder, k, looks=600, gaps=(), like_chip=False, trouble={}, real_air=False, true_nose=False):
    """Flies trip k in both sims with the same moves and gaps, and gives which body it was, her hard hits and her contacts."""
    rng = np.random.default_rng(k)
    kind = (*EYES, "random")[k % 4]
    path = body_file(folder, **(EYES[kind] if kind in EYES else random_body(rng)))
    home, room = pool([12_000 + k], [int(rng.choice((0, 5, 9)))])[0], ({"shake": True}, {"air": 0.05}, {"air": 0.15}, {})[k // 4 % 4]
    room |= {"like_chip": like_chip, "real_air": real_air, "true_nose": true_nose}
    real, fast = Normal(homes=[home], body_path=path, **room), FastEnv(homes=[home], body_path=path, gaps=gaps, **room)
    first, _ = fast.reset(seed=k)
    real.trouble = fast.trouble._replace(broken=0.0)
    np.testing.assert_array_equal(real.reset(seed=k)[0], first)
    fast.trouble = fast.trouble._replace(**trouble)
    real.flat_at = fast.trouble.flat_at_s
    if gaps or trouble:
        real.trouble, real.physics, real.draft, real.chip = fast.trouble, fast.physics, fast.draft, fast.chip
        real.np_random.bit_generator.state = fast.np_random.bit_generator.state
    hits = touches = 0
    for t in range(looks):
        move = int(rng.integers(5)) if t % 40 < 10 else E.FORWARD
        (a, reward_a, _, late_a, info_a), (b, reward_b, _, late_b, info_b) = real.step(move), fast.step(move)
        np.testing.assert_allclose(b, a, atol=1e-6)
        np.testing.assert_allclose([*fast.pos, *fast.vel, fast.heading, fast.spin, *fast.now[-2:], reward_b, info_b["new_floor"]],
                                   [*real.pos, *real.vel, real.heading, real.spin, *real.read, reward_a, info_a["new_floor"]], atol=1e-6)
        touches += info_b["contacts"]
        assert (late_a, info_a["hard"], real.contacts) == (late_b, info_b["hard"], touches)
        hits += info_a["hard"]
    assert real.floor_seen() == fast.floor_seen()
    return kind, hits, touches


def test_the_fast_sim_flies_step_by_step_like_the_normal_one(tmp_path):
    flights = [same_flight(tmp_path, k, looks=300) for k in range(8)]
    assert {kind for kind, *_ in flights} == {*EYES, "random"} and sum(touches for *_, touches in flights) > 0


@pytest.mark.parametrize("like_chip", [False, True], ids=["old body", "like the chip"])
@pytest.mark.parametrize("gaps", [*((gap,) for gap in GAPS), GAPS], ids=" ".join)
def test_with_a_gap_on_it_still_flies_like_the_normal_one(tmp_path, gaps, like_chip):
    assert {same_flight(tmp_path, k, looks=300, gaps=gaps, like_chip=like_chip)[0] for k in range(4)} == {*EYES, "random"}


@pytest.mark.parametrize("trouble", [{}, {"freeze_at_s": 7.0, "freeze_every_s": 20.0, "freeze_for_s": 5.0}, {"flat_at_s": 31.0}, {"broken": 0.3}], ids=str)
def test_like_the_chip_both_sims_still_fly_the_same(tmp_path, trouble):
    for k in range(8):
        same_flight(tmp_path, k, looks=300, like_chip=True, trouble=trouble)


@pytest.mark.parametrize("like_chip", [False, True], ids=["old body", "like the chip"])
def test_in_home_air_both_sims_still_fly_the_same(tmp_path, like_chip):
    flights = [same_flight(tmp_path, k, looks=300, like_chip=like_chip, real_air=True, gaps=("air",) * (k % 2)) for k in range(16)]
    assert sum(touches for *_, touches in flights) > 0


@pytest.mark.parametrize("trouble", [{}, {"freeze_at_s": 7.0, "freeze_every_s": 20.0, "freeze_for_s": 5.0}, {"broken": 0.3}], ids=str)
@pytest.mark.parametrize("like_chip", [False, True], ids=["old body", "like the chip"])
def test_with_the_true_nose_both_sims_still_fly_the_same(tmp_path, like_chip, trouble):
    for k in range(8):
        same_flight(tmp_path, k, looks=300, like_chip=like_chip, trouble=trouble, true_nose=True, real_air=k > 3)


def hard_spots(home, dice, n):
    """n places she fits, looking at or just past a doorway, a corner or a thin thing, or with her nose on a wall."""
    boxes, room = np.array(home["boxes"], float), np.array(home["size"], float)
    doors = np.array(home["doors"], float).reshape(-1, 4)
    thin = np.concatenate([[x, y, x + 0.02, y + 0.02] for x, y in dice.uniform(0.3, room - 0.3, (40, 2))]).reshape(-1, 4)
    boxes = np.vstack([boxes, thin])
    kinds = {"doorway": doors, "corner": boxes[:-len(thin)], "thin thing": thin, "wall": np.array([[0.0, y, 0.0, y] for y in dice.uniform(0.4, room[1] - 0.4, 40)])}
    while n:
        kind = str(dice.choice([k for k, v in kinds.items() if len(v)]))
        x0, y0, x1, y1 = kinds[kind][dice.integers(len(kinds[kind]))]
        aim = np.array([dice.choice((x0, x1)), dice.choice((y0, y1))])
        away, turn = (dice.choice((0.3491, 3.4)), np.pi) if kind == "wall" else (dice.uniform(0.36, 3.5), dice.uniform(-np.pi, np.pi))
        spot = aim - away * np.array([np.cos(turn), np.sin(turn)])
        if min(*spot, *(room - spot)) > 0.349 and E._gaps(boxes, spot).min() > 0.349:
            n -= 1
            yield kind, spot, turn + dice.uniform(-0.3, 0.3), boxes, room


def test_the_fast_nose_hears_what_sensor_py_says_beside_doorways_corners_thin_things_and_walls():
    dice, seen, sunny = np.random.default_rng(6), [], 0
    for home in pool(range(49_400, 49_412), [9]):
        for kind, spot, way, boxes, room in hard_spots(home, dice, 100):
            eye, shine = (sensor.TYPICAL if dice.random() < 0.3 else sensor.draw(dice))._replace(turned=bool(dice.integers(2))), sensor.shines(dice, len(home["walls"]), len(boxes) - len(home["walls"]))
            eye = eye._replace(light=200.0) if dice.random() < 0.2 else eye
            weak, r = dice.random(4 + len(boxes)) < dice.choice((0, 0.2)), 0.349 - dice.choice((0, 0.04))
            status, metres, wobble = sensor.look(*spot, way, r, room, boxes, np.where(weak, 0.0, shine), eye)
            heard = fast.nose(*spot, way, r, room, boxes, weak, shine, np.array((*eye, *fast.SENSOR), float))
            assert heard == pytest.approx((sensor.passed_on(status, metres), wobble), abs=1e-9), (home["seed"], kind, spot, way)
            seen.append((kind, status))
            sunny += eye.light == 200 and status == 0
    assert {kind for kind, status in seen if status == 0} == {"doorway", "corner", "thin thing", "wall"} and {status for _, status in seen} == {0, 1, 2, 3, 4} and sunny > 9


@pytest.mark.parametrize("like_chip", [False, True], ids=["old body", "like the chip"])
@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_a_thin_arm_before_a_wall_stops_the_old_nose_but_the_true_one_mixes_it_with_the_wall(Env, like_chip):
    """2 of her 27 lines hit the arm, 0.331 m away, and 25 hit the wall, 2 m away. Light fades with distance squared, so that's the sum below."""
    heard = {}
    for true_nose in (False, True):
        env = Env(homes=pool([10_030], [0]), like_chip=like_chip, true_nose=true_nose)
        env.reset(seed=1)
        env.pos, env.heading, env.room, env.boxes = np.array([3.0, 5.0]), 0.0, np.array([5.349, 10.0]), np.array([[3.679, 5.0, 3.70, 5.006]])
        env.eye, env.shine, env.weak = sensor.TYPICAL, np.full(5, 0.7), np.zeros(5, bool)
        if Env is FastEnv:
            env.now[:6] = [*env.pos, 0, 0, 0, 0]
        looks = [env.step(E.IDLE) and (env.now[-2] if Env is FastEnv else env.read[0]) for _ in range(60)]
        heard[true_nose] = np.median(looks)
    assert heard == {False: pytest.approx(0.331, abs=0.02), True: pytest.approx((2 / 0.331 + 25 / 2) / (2 / 0.331 ** 2 + 25 / 2 ** 2), abs=0.02)}


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_light_paint_and_chip_are_drawn_each_trip_from_sensor_py_or_fixed_for_a_test(Env):
    home, lights = pool([12_007], [9])[0], set()
    walls, things, fixed = 4 + len(home["walls"]), len(home["boxes"]) - len(home["walls"]), {"light": 5.0, "paint": 0.7, "things": 0.3}
    assert walls - 4 != things
    drawn, tested = Env(homes=[home], true_nose=True), Env(homes=[home], true_nose=True, nose_fixed=fixed)
    for seed in range(20):
        drawn.reset(seed=seed), tested.reset(seed=seed)
        lights.add(drawn.eye.light)
        assert all(low <= getattr(drawn.eye, name) <= high for name, (low, high) in sensor.RANGES.items())
        assert len(set(drawn.shine[:walls])) == 1 and len({drawn.shine[0], *drawn.shine[walls:]}) == 1 + things
        assert tested.eye == drawn.eye._replace(light=5.0) and set(tested.shine[:walls]) == {0.7} and set(tested.shine[walls:]) == {0.3}
        for name, part, rest in (("paint", slice(walls), slice(walls, None)), ("things", slice(walls, None), slice(walls))):
            one = Env(homes=[home], true_nose=True, nose_fixed={name: 0.7})
            one.reset(seed=seed)
            assert set(one.shine[part]) == {0.7} and list(one.shine[rest]) == list(drawn.shine[rest]), name
    assert len(lights) == 20
    with pytest.raises(ValueError, match="lihgt"):
        Env(homes=[home], true_nose=True, nose_fixed={"lihgt": 5.0})
    with pytest.raises(ValueError, match="true_nose"):
        Env(homes=[home], nose_fixed=fixed)


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_her_first_look_and_every_later_one_go_by_the_same_light(Env):
    heard = {}
    for light in (1.0, 200.0):
        env = Env(homes=pool([12_000], [9]), like_chip=True, true_nose=True, nose_fixed={"light": light})
        for seed in range(12):
            env.reset(seed=seed)
            for look in range(4):
                read = env.now[-2] if look and Env is FastEnv else env.read[0]
                status, metres, wobble = sensor.look(*env.pos, env.heading, env.radius, env.room, env.boxes, env.shine, env.eye)
                assert read == pytest.approx(sensor.passed_on(status, metres), abs=5 * wobble + 1e-9), (light, seed, look)
                heard.setdefault((light, look > 0), []).append(read)
                env.step(E.IDLE)
    assert all(np.mean(np.array(heard[200.0, later]) > 9) > np.mean(np.array(heard[1.0, later]) > 9) + 0.3 for later in (False, True))


def test_only_the_light_makes_sun_for_the_true_nose_and_only_sees_m_for_the_old_one(tmp_path):
    for k in range(4):
        same_flight(tmp_path, k, looks=300, gaps=GAPS, like_chip=True, true_nose=True)
    old, true = (FastEnv(homes=pool([12_000], [9]), gaps=("sun",), like_chip=True, true_nose=on) for on in (False, True))
    old.reset(seed=1), true.reset(seed=1)
    assert old.trouble.sees_m <= 3 and not old.eye and true.trouble.sees_m == math.inf and 1 <= true.eye.light <= 50
    true.trouble = true.trouble._replace(sees_m=1.0)
    with pytest.raises(ValueError, match="sun twice"):
        true.step(E.IDLE)


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_home_air_that_stands_still_changes_no_number(Env):
    flown = []
    for real_air in (False, True):
        env, dice = Env(homes=pool([12_009], [9]), like_chip=True, shake=True, real_air=real_air), np.random.default_rng(1)
        env.reset(seed=1)
        env.draft = (0.0, *env.draft[1:])
        if Env is FastEnv and not real_air:
            env.air_now[0] = 0
        flown.append([np.append(env.step(int(dice.integers(5)))[0], [*env.pos, *env.vel]) for _ in range(300)])
    np.testing.assert_array_equal(*flown)


def light_env(Env, monkeypatch, height, vel=(0.0, 0.0)):
    """No drag and flaps still, in a 40 m room with made-up air: height is the map home_air.py makes its wind from, x and y from the middle."""
    monkeypatch.setattr(home_air, "height", lambda x, y, clock, *_: height(x - 20, y - 20, clock))
    monkeypatch.setattr(home_air, "STRENGTH", 1.0)
    monkeypatch.setattr(home_air, "carry", getattr(home_air.carry, "py_func", home_air.carry))
    env = Env(homes=pool([10_030], [0]), air=1.0, real_air=True)
    env.reset(seed=10_030)
    env.physics = env.physics._replace(drag=0.0)
    env.pos, env.vel, env.room, env.boxes = np.array([20.5, 20.3]), np.array(vel), np.array([40.0, 40.0]), np.empty((0, 4))
    if Env is FastEnv:
        env.now[:4] = [*env.pos, *env.vel]
    return env


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_air_that_speeds_up_everywhere_takes_a_weightless_her_along_exactly(Env, monkeypatch):
    env = light_env(Env, monkeypatch, lambda x, y, clock: 0.002 * clock * (0.6 * y - 0.8 * x))
    for looks in range(1, 101):
        env.step(E.IDLE)
        assert env.vel == pytest.approx(0.002 * 0.3 * looks * np.array([0.6, 0.8]), abs=1e-9)
    assert env.pos - [20.5, 20.3] == pytest.approx(0.002 * 30 ** 2 / 2 * np.array([0.6, 0.8]), rel=0.01)


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_air_that_flows_at_a_wall_and_turns_aside_pushes_a_still_her_away_from_there(Env, monkeypatch):
    env = light_env(Env, monkeypatch, lambda x, y, clock: 0.1 * x * y)
    for _ in range(50):
        env.step(E.IDLE)
    assert env.pos - 20 == pytest.approx(np.array([0.5, 0.3]) * math.cosh(0.1 * 15), rel=0.03)


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_air_that_spins_like_a_plate_takes_her_once_round_and_back_to_within_3_mm(Env, monkeypatch):
    env = light_env(Env, monkeypatch, lambda x, y, clock: -0.1 * (x * x + y * y) / 2, vel=(-0.03, 0.05))
    way, turned = [env.step(E.IDLE) and env.pos - 20 for _ in range(210)], 0.1 * 63
    assert 1000 * way[-1] == pytest.approx([500 * math.cos(turned) - 300 * math.sin(turned), 500 * math.sin(turned) + 300 * math.cos(turned)], abs=3)
    assert 1000 * np.hypot(*np.transpose(way)) == pytest.approx(1000 * np.hypot(0.5, 0.3), abs=3)


def chip_env(Env=RealBodyEnv, **values):
    """In the middle of an empty 40 m room, in still air, with perfect sensors, like the chip."""
    with tempfile.TemporaryDirectory() as folder:
        env = Env(body_path=body_file(folder, **{"sensor_noise_m": 0.0, "sensor_dropout": 0.0, "wifi_loss_rate": 0.0, **values}), like_chip=True)
    env.reset(seed=10_030)
    env.pos, env.heading, env.room, env.boxes = np.array([20.0, 20.0]), 0.0, np.array([40.0, 40.0]), np.empty((0, 4))
    env.read = env._read()
    if Env is FastEnv:
        env.now[:6] = [*env.pos, *env.vel, env.heading, env.spin]
    return env


def test_her_push_grows_with_the_square_of_her_flap_power():
    pushes, env = [], chip_env()
    env._fly = lambda push: pushes.append(push.copy()) or 0.0
    for _ in range(5):
        env.step(E.FORWARD)
    assert pushes[-1] == pytest.approx([0.36, 0.36])


def test_one_bad_look_in_100_backs_her_off_as_often_as_on_her_board():
    env, backing = FastEnv(homes=pool([12_000], [0]), like_chip=True), 0
    env.reset(seed=1)
    env.room, env.boxes, env.trouble = np.array([400.0, 400.0]), np.empty((0, 4)), env.trouble._replace(broken=0.01)
    for _ in range(12_000):
        env.now[:2] = 200.0
        env.step(E.FORWARD)
        backing += env.now[8] > 0
    assert backing / 12_000 == pytest.approx(0.224, abs=0.02)


def test_she_sees_the_nearest_thing_in_her_cone_and_no_fan_of_rays_finds_a_nearer_one():
    rng, eyes = np.random.default_rng(4), []
    for home in pool(range(12_000, 12_040), [9]):
        env = RealBodyEnv(homes=[home], like_chip=True)
        env.reset(seed=home["seed"])
        env.heading = rng.uniform(-np.pi, np.pi)
        for aim, seen in zip(env.aims, env.gaps()):
            way = env.heading + aim
            eye = env.pos + (env.radius - 0.001) * np.array([math.cos(way), math.sin(way)])
            fans = [min(lidar(eye, a, env.room, env.boxes, 1, 4.0)[0] * 4 for a in way + env.chip.half_cone * np.linspace(-1, 1, n)) - 0.001 for n in (2, 9, 501)]
            eyes.append([fan - seen for fan in fans])
    two, nine, many = np.array(eyes).T
    assert min(two.min(), nine.min(), many.min()) > -1e-9 and many.max() < 0.002 < nine.max() < two.max()


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_her_flaps_row_so_her_push_fades_as_she_speeds_up_and_stopped_flaps_drag(Env):
    def after(move, seconds, fold, vel=(0.0, 0.0), power=1.0, **physics):
        env = chip_env(Env, default_power=power, wifi_delay_ms=0)
        env.chip, env.physics = env.chip._replace(fold=fold), env.physics._replace(**physics)
        env.vel = np.array(vel)
        if Env is FastEnv:
            env.now[:6] = [*env.pos, *env.vel, env.heading, env.spin]
        for _ in range(round(seconds / 0.3)):
            env.step(move)
        return env
    middle = after(E.IDLE, 0, 1.0).physics
    assert after(E.FORWARD, 170, 1.0, drag=0.0).vel[0] == pytest.approx(0.083, abs=0.001)
    worked_out_by_someone_else = {1.0: (0.061, 0.035), 0.75: (0.085, 0.050), 0.5: (0.114, 0.067), 0.25: (0.148, 0.088)}
    for fold, speeds in worked_out_by_someone_else.items():
        assert [after(E.FORWARD, 130, fold, power=power).vel[0] for power in (1.0, 0.6)] == pytest.approx(speeds, rel=0.12)
    assert after(E.RIGHT, 170, 1.0, spin_top=1e6, spin_up=1e6 * middle.spin_up / middle.spin_top).spin == pytest.approx(0.153, abs=0.003)
    slowing = [(1 / after(E.IDLE, 30, fold, vel=(0.1, 0.0)).vel[0] - 10) / 30 for fold in (1.0, 0.0)]
    assert slowing[0] == pytest.approx(middle.drag + 0.15 * middle.thrust / 0.1 ** 2, rel=0.03) and middle.drag < slowing[1] < slowing[0]
    folds = [chip(BODY, np.random.default_rng(seed)).fold for seed in range(300)]
    assert chip(BODY).fold == 1 and 0 <= min(folds) < 0.02 and 0.98 < max(folds) <= 1


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_flying_into_a_wind_is_the_same_as_flying_faster_in_still_air(Env):
    def flown(vel, wind):
        env = chip_env(Env)
        env.chip, env.vel, env.draft = env.chip._replace(fold=0.5), np.array([vel, 0.0]), (wind, np.pi, np.full(2, np.inf), np.zeros(2))
        if Env is FastEnv:
            env.now[2], env.air_now = vel, np.array([wind, np.pi, np.inf, np.inf, 0, 0])
        for _ in range(40):
            env.step(E.FORWARD)
        return env.vel[0]
    assert flown(0.1, 0.0) == pytest.approx(flown(0.0, 0.1) + 0.1, abs=1e-9)


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_flaps_that_fold_one_way_push_her_ahead_when_she_backs_up_and_harder_when_she_turns(Env):
    def speed(move, fold, looks=200):
        env = chip_env(Env)
        env.chip = env.chip._replace(fold=fold)
        for _ in range(looks):
            env.step(move)
        return env.vel[0]
    assert speed(E.BACK, 1.0) == pytest.approx(-speed(E.FORWARD, 1.0)) and speed(E.RIGHT, 1.0, 10) == pytest.approx(0, abs=1e-4)
    assert speed(E.BACK, 0.75) < 0 < speed(E.BACK, 0.4) < speed(E.BACK, 0.0)
    assert speed(E.RIGHT, 0.4, 10) > 2 * speed(E.BACK, 0.4, 10) > 0


def test_a_thin_thing_12_degrees_to_the_side_is_only_seen_when_her_sensor_is_turned_on_her_nose():
    env, turned = chip_env(), math.radians(27 / 2)
    for k, aim in enumerate(env.aims):
        for off, seen_level, seen_turned in ((-12, False, True), (12, False, True), (-9, True, True), (9, True, True), (14, False, False)):
            way = aim + math.radians(off)
            spot = env.pos + (env.radius - 0.001) * np.array([math.cos(aim), math.sin(aim)]) + [math.cos(way), math.sin(way)]
            env.boxes = np.array([[*spot - 0.002, *spot + 0.002]])
            for cones, seen in (({}, seen_level), ({"half_cone": turned}, seen_level if k else seen_turned), ({"left_half_cone": turned}, seen_turned if k else seen_level)):
                env.chip = chip(BODY)._replace(**cones)
                assert (env.gaps()[k] < 1.01) == seen, (k, off, cones)
    drawn = np.degrees([chip(BODY, np.random.default_rng(seed))[-2:] for seed in range(300)]) * 2
    assert 19.2 < drawn.min() < 19.6 and 26.7 < drawn.max() <= 27 and abs(np.corrcoef(drawn.T)[0, 1]) < 0.2


def test_what_nobody_measured_is_drawn_from_its_whole_range_and_never_past_her_strongest_push():
    drawn, strongest = [chip(BODY, np.random.default_rng(seed)) for seed in range(2000)], []
    for name, low, high in (("curve", 1, 2), ("late_s", 0.022, 0.122), ("fold", 0, 1)):
        got = [getattr(one, name) for one in drawn]
        assert [min(got), max(got)] == pytest.approx([low, high], abs=0.01 * (high - low)) and low <= min(got) <= max(got) <= high, name
    assert chip(BODY)[:4] == pytest.approx((2, 0.072, 2 * 0.02 ** 2, 1)) and {one.missed for one in drawn} == {chip(BODY).missed}
    for Env, on in ((RealBodyEnv, {"shake": True}), (FastEnv, {"gaps": ("push",)})):
        env = Env(homes=pool([12_000], [0]), like_chip=True, **on)
        for _ in range(1000):
            env.reset()
            strongest.append(env.physics.thrust * row(1.0, 0.0, env.chip.fold))
    assert 0.0155 < max(strongest) <= 0.016 + 1e-12 and env.ranges.thrust[1] == 0.016


@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_one_lost_move_keeps_her_going_and_lost_moves_do_happen(Env):
    env = chip_env(Env)
    def flaps():
        return env.now[6:8].copy() if Env is FastEnv else env.firmware.power.copy()
    for _ in range(10):
        env.step(E.FORWARD)
    env.chip = env.chip._replace(missed=1.0)
    env.step(E.IDLE)
    assert flaps() == pytest.approx([0.6 - 1.5 * 0.028] * 2)
    env.chip, went = env.chip._replace(missed=0.3), []
    for _ in range(600):
        for move in (E.IDLE, E.IDLE, E.IDLE, E.FORWARD):
            env.step(move)
        went.append(flaps().max() > 0)
    assert np.mean(went) == pytest.approx(0.7, abs=0.05)


@pytest.mark.parametrize("what", ["silent sensor", "lost moves", "flat battery"])
def test_her_board_stops_her_flaps_after(what):
    env = chip_env()
    for _ in range(10):
        env.step(E.FORWARD)
    assert env.firmware.power == pytest.approx([0.6, 0.6])
    if what == "silent sensor":
        env._look = lambda: np.array([0.0, 4.0])
    if what == "lost moves":
        env.chip = env.chip._replace(missed=1.0)
    if what == "flat battery":
        env.flat_at = env.clock
    for _ in range(5):
        env.step(E.FORWARD)
    assert env.firmware.power.tolist() == [0, 0]


def test_a_move_lands_72_ms_late():
    env, powers = chip_env(), []
    env._fly = lambda _: powers.append(env.firmware.power[0]) or 0.0
    env.step(E.FORWARD)
    assert powers == pytest.approx([1.5 * 0.028, 1.5 * 0.128, 1.5 * 0.228])


@pytest.mark.parametrize("like_chip", [False, True], ids=["old body", "like the chip"])
@pytest.mark.parametrize("Env", [RealBodyEnv, FastEnv])
def test_a_sensor_that_reaches_4_m_sees_nothing_in_a_huge_room(tmp_path, Env, like_chip):
    env, seen = Env(body_path=body_file(tmp_path, sensor_max_m=4.0), like_chip=like_chip), 0
    env.reset(seed=10_030)
    env.pos[:], env.room, env.boxes = 200.0, np.array([400.0, 400.0]), np.empty((0, 4))
    if Env is FastEnv:
        env.now[:2] = 200.0
    for _ in range(200):
        seen += (env.step(E.IDLE)[0][-10:-8] < 1).any()
    assert seen == 0


def test_the_fast_sim_slides_along_a_wall_made_of_two_pieces_like_along_one():
    ends = []
    for pieces in ([[0, 0, 4, 1]], [[0, 0, 2, 1], [2, 0, 4, 1]]):
        env = FastEnv(like_chip=True)
        env.reset(seed=10_030)
        env.room, env.boxes, env.weak, env.trouble = np.array([4.0, 4.0]), np.array(pieces, float), np.zeros(6, bool), env.trouble._replace(broken=0.0)
        env.now[:6] = [1.99, 1 + env.radius, 0.1, -0.01, 0.0, 0.0]
        env.step(E.IDLE)
        ends.append([*env.pos, *env.vel])
    assert ends[0] == pytest.approx(ends[1]) and ends[0][0] > 2.01


def test_like_the_chip_her_trip_has_other_dice_than_her_house():
    for seed in range(13_000, 13_020):
        env = RealBodyEnv(homes=pool([seed], [9]), like_chip=True)
        env.reset(seed=seed)
        assert np.abs(np.random.default_rng(seed).random(100) - (env.draft[1] + np.pi) / (2 * np.pi)).min() > 1e-9, seed


def test_like_the_chip_a_sealed_seed_is_still_refused(monkeypatch):
    monkeypatch.setattr(E, "VALIDATION_SEEDS", range(15_100, 15_102))
    with pytest.raises(ValueError, match="held out"):
        RealBodyEnv(like_chip=True).reset(seed=15_100)


def test_she_backs_off_for_12_steps_not_13():
    for like_chip, steps in ((False, 13), (True, 12)):
        firmware, backing = Firmware(like_chip=like_chip), 1
        firmware.tick(E.FORWARD, 0.3, 4.0, np.random.default_rng(0))
        while firmware.escape > 0:
            firmware.tick(E.FORWARD, 4.0, 4.0, None)
            backing += 1
        assert backing == steps


@pytest.mark.parametrize(("gap", "ranges"), [
    ("push", {"thrust": (0.0019, 0.016)}), ("sun", {"sees_m": (0.76, 3.0)}), ("bad", {"broken": (0.01, 0.01)}),
    ("flaps", {"left_push": (0.8, 1.0), "right_push": (0.8, 1.0)}), ("air", {"air": (0.0, TOP_AIR)})])
def test_each_gap_is_drawn_fresh_every_trip_and_moves_nothing_else(gap, ranges):
    env, trips = FastEnv(homes=pool([12_000], [0]), air=0.05, gaps=(gap,)), []
    for _ in range(300):
        env.reset()
        trips.append({**env.trouble._asdict(), **env.physics._asdict(), "air": env.air_now[0]})
        assert max(env.trouble.left_push, env.trouble.right_push) == 1
    usual = {**Trouble()._asdict(), **env.nominal._asdict(), "air": 0.05}
    for name in usual:
        low, high = ranges.get(name, (usual[name], usual[name]))
        drawn = [trip[name] for trip in trips]
        assert low <= min(drawn) and max(drawn) <= high and (low == high or np.ptp(drawn) > 0.9 * (high - low)), name


def test_the_fast_sim_says_no_to_a_gap_it_does_not_know():
    with pytest.raises(ValueError, match="sunny"):
        FastEnv(homes=[], gaps=("sunny",))


def test_the_fast_sim_says_no_to_a_body_it_cannot_fly(tmp_path):
    with pytest.raises(ValueError, match="one balloon"):
        FastEnv(homes=[], body_path=body_file(tmp_path, balloon_count=2))


@pytest.mark.parametrize("env", (FastEnv, RealBodyEnv))
def test_she_can_turn_her_nose_out_of_a_notch(env):
    """A box leans over the wall behind her and her nose is 30 cm from another one, so every move backs her into the notch.
    Turning on the spot is a choice of this round model and a guess about the real Belfy, whose flaps stick out and could catch."""
    lean = 1.0 - math.sqrt(BODY_R ** 2 - (BODY_R - 0.4) ** 2)
    her = env(homes=pool([12_000], [0]), like_chip=True)
    her.reset(seed=0)
    her.room, her.boxes = np.array([3.0, 3.0]), np.array([[0.2, 0.4, lean, 0.9], [1.3 + BODY_R, 0.0, 1.4 + BODY_R, 3.0]])
    her.pos, her.vel, her.heading, her.spin = np.array([1.0, BODY_R]), np.zeros(2), 0.0, 0.0
    if env is FastEnv:
        her.now[:6], her.weak = [*her.pos, 0, 0, 0, 0], np.zeros(6, bool)
    for _ in range(400):
        her.step(E.RIGHT)
    assert abs(her.heading) > 0.5, (her.pos, her.heading)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        for like_chip, gaps in ((on, gaps) for on in (False, True) for gaps in ((), *((gap,) for gap in GAPS), GAPS)):
            flights = [same_flight(folder, k, gaps=gaps, like_chip=like_chip) for k in range(*map(int, sys.argv[1:]))]
            print(f"{'like the chip' if like_chip else 'old body'}, {' '.join(gaps) or 'no gap'}: {len(flights)} trips the same at every look, {sum(f[1] for f in flights)} hard hits, {sum(f[2] for f in flights)} contacts", flush=True)
