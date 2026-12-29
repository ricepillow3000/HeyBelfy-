"""Every track and video in here is FAKE, made from answers we picked, to check that the script finds those answers again."""
import math
import pathlib
import sys

import numpy as np
import pytest

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]

import fit_flight
import flap_ideas

DRAG, PUSH, SPIN_DRAG, SPIN_PUSH = 0.29, 0.0053, 0.19, 0.0436


def fake_run(kind, rng, way=0.0, start=0.2, seconds=12, noise=0.005, missing=0.2, wind=(0.01, -0.005), wander=0.005):
    dt, on = 0.01, kind in ("fly", "turn")
    ahead = np.array([math.cos(way), math.sin(way)])
    air = np.array(wind) + rng.normal(0, wander, 2)
    place, speed, angle, rate = -0.8 * ahead, start * ahead * (not on), way, start * 3 * (kind == "spin") + 0.0
    rows = []
    for step in range(int(seconds / dt)):
        if step % 10 == 0 and rng.random() > missing:
            rows.append((step * dt, *(place + rng.normal(0, noise, 2)), angle + rng.normal(0, 0.02)))
        felt = speed - air
        speed = speed + dt * (PUSH * (kind == "fly") * ahead - DRAG * np.hypot(*felt) * felt)
        rate += dt * (SPIN_PUSH * (kind == "turn") - SPIN_DRAG * abs(rate) * rate)
        place, angle = place + dt * speed, angle + dt * rate
    return kind, np.array(rows)


def fake_session(seed, **how):
    rng = np.random.default_rng(seed)
    return [fake_run(kind, rng, way=i * math.pi, **how) for kind in ("glide", "fly", "spin", "turn") for i in range(6)]


def test_it_finds_the_push_drag_speed_and_turning_we_hid_in_fake_tracks():
    found = fit_flight.fit(fake_session(1))
    hidden = {"drag_per_m": DRAG, "thrust_m_s2": PUSH, "top_speed_m_s": math.sqrt(PUSH / DRAG),
              "turn_rate_rad_s": math.sqrt(SPIN_PUSH / SPIN_DRAG), "spin_up_s": 1 / math.sqrt(SPIN_PUSH * SPIN_DRAG)}
    for name, true in hidden.items():
        value, give = found[name]
        assert abs(value - true) < max(give, 0.02 * true), name
        assert give < 0.7 * true, name


def test_with_no_motor_runs_it_gives_drag_and_never_makes_up_a_push():
    found = fit_flight.fit([run for run in fake_session(2) if run[0] in ("glide", "spin")])
    assert "drag_per_m" in found and not {"thrust_m_s2", "top_speed_m_s", "turn_rate_rad_s"} & set(found)


def test_shakier_dots_give_wider_error_bars():
    calm, shaky = (fit_flight.fit([r for r in fake_session(3, noise=n, wander=0) if r[0] == "glide"])["drag_per_m"][1] for n in (0.002, 0.03))
    assert shaky > 2 * calm


def test_one_run_is_not_enough_for_an_error_bar():
    with pytest.raises(ValueError, match="at least 3"):
        fit_flight.fit(fake_session(4)[:1])


def fake_frames(rng, wide=320, tall=240, tilt=(0.06, -0.04), missing=0.15, way=1):
    """A FAKE phone on the floor looking up, a bit crooked. Her two dots drift across, sink a little and turn, blurry and noisy."""
    a, b = tilt
    lean = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]) @ np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rows, columns = np.mgrid[:tall, :wide]
    for t in np.arange(0, 6, 0.1):
        frame = np.full((tall, wide, 3), 120.0) + 40 * np.sin(columns / 25)[..., None]
        for blur in (0, 0.02, 0.04):
            when, nose = t + blur, 0.5 + 0.1 * (t + blur)
            for side, color in ((1, fit_flight.FRONT), (-1, fit_flight.BACK)):
                x, y, z = lean @ [way * (0.15 * when - 0.45) + side * 0.15 * math.cos(nose), 0.05 * when - 0.1 + side * 0.15 * math.sin(nose), 1.5 - 0.01 * when]
                spot = np.hypot(columns - wide / 2 - 0.8 * wide * x / z, rows - tall / 2 + 0.8 * wide * y / z) < 7
                frame[spot] += (np.array(color) - frame[spot]) / 3
        if rng.random() < missing:
            frame[:] = 90
        yield t, np.clip(frame + rng.normal(0, 8, frame.shape), 0, 255).astype(np.uint8)


def test_it_follows_the_dots_in_a_fake_blurry_crooked_video_with_missing_frames():
    track = fit_flight.tracks([fit_flight.spots(fake_frames(np.random.default_rng(5)))], 0.30)[0]
    t, x, y, angle = track.T
    assert 40 <= len(track) < 60
    assert np.polyfit(t, x, 1)[0] == pytest.approx(0.15, abs=0.004)
    assert np.polyfit(t, y, 1)[0] == pytest.approx(0.05, abs=0.004)
    assert np.polyfit(t, angle, 1)[0] == pytest.approx(0.1, abs=0.005)


def test_a_phone_that_leans_does_not_bend_a_straight_path():
    clips = [fit_flight.spots(fake_frames(np.random.default_rng(8), tilt=(0, -0.08), missing=0, way=way)) for way in (1, -1)]
    for track in fit_flight.tracks(clips, 0.30):
        assert abs(np.polyfit(track[:, 0], track[:, 1], 2)[0]) < 0.0003


def test_a_video_without_dots_says_so():
    with pytest.raises(ValueError, match="dots"):
        fit_flight.spots((t, np.full((60, 80, 3), 120, np.uint8)) for t in range(20))


def test_typed_numbers_work_like_a_video(tmp_path):
    _, rows = fake_run("glide", np.random.default_rng(6))
    file = tmp_path / "fake.csv"
    np.savetxt(file, np.column_stack([rows[:, :3], np.degrees(rows[:, 3])]), delimiter=",", header="t,x,y,deg", comments="")
    assert fit_flight.load([f"glide={file}"], 0.30)[0][1] == pytest.approx(rows)


def test_the_hanging_stick_shows_where_the_push_runs_out(tmp_path):
    names = []
    times, _, speeds = flap_ideas.row(flap_ideas.TODAY, np.zeros(1), at=flap_ideas.ARM_AT, mass=0.09, seconds=24)
    ends = speeds[times > 20].mean()
    for i in range(6):
        rng = np.random.default_rng(i)
        turned = np.degrees(np.cumsum(speeds[:, 0]) * flap_ideas.DT / 0.5)[::200] * (-1) ** i + np.degrees(rng.normal(0, 0.004) / 0.5) * times[::200]
        names.append(f"stick={tmp_path / f'fake{i}.csv'}")
        np.savetxt(tmp_path / f"fake{i}.csv", np.column_stack([times[::200], 0 * turned, 0 * turned, turned + rng.normal(0, 1, len(turned))]), delimiter=",", header="t,x,y,deg", comments="")
    found, give = fit_flight.fit(fit_flight.load(names, 1.0))["push_ends_m_s"]
    assert found == pytest.approx(ends, rel=0.08)
    assert abs(found - ends) < give < 0.2 * ends


def test_a_dot_half_out_of_the_picture_is_skipped():
    frame = np.full((60, 80, 3), 120, np.uint8)
    frame[20:30, 40:50], frame[20:30, 0:6] = fit_flight.FRONT, fit_flight.BACK
    assert fit_flight.dots(frame) is None
    frame[20:30, 0:6], frame[20:30, 10:20] = 120, fit_flight.BACK
    assert fit_flight.dots(frame) == pytest.approx([44.5, 24.5, 14.5, 24.5])


def test_two_stick_runs_are_not_enough_either():
    rows = np.column_stack([np.arange(9), np.zeros((9, 2)), np.arange(9)])
    with pytest.raises(ValueError, match="at least 3"):
        fit_flight.fit([("stick", rows)] * 2)
