import json
import pathlib
import shutil
import subprocess
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HOME = pathlib.Path("sim/runs/real_body")
CHIP = pathlib.Path("hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino")
FILES = [HOME / name for name in ("blueprint.py", "blueprint_words.md", "body.py", "body.json", "real_body.py", "fast.py", "BLUEPRINT.md")] + [CHIP]


def run(root, *args):
    done = subprocess.run([sys.executable, str(root / HOME / "blueprint.py"), *args], check=False, capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


@pytest.fixture
def twin(tmp_path):
    for file in FILES:
        (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / file, tmp_path / file)
    return tmp_path


def swap(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, (path.name, old)
    path.write_text(text.replace(old, new), encoding="utf-8")


def edit(root, **values):
    path = root / HOME / "body.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    for key, value in values.items():
        if value is None:
            del raw[key]
        else:
            raw[key].update(value)
    path.write_text(json.dumps(raw), encoding="utf-8")


def written(root):
    assert run(root)[0] == 0
    return (root / HOME / "BLUEPRINT.md").read_text(encoding="utf-8")


def test_the_saved_blueprint_is_true_today():
    assert run(ROOT, "--check") == (0, "The blueprint is true today.\n")


def test_an_old_page_fails_and_names_the_number_that_moved(twin):
    edit(twin, lift_g={"value": 68.0})
    code, said = run(twin, "--check")
    assert code == 1 and "BLUEPRINT.md" in said and "lift_g" in said and "thrust_m_s2" not in said
    written(twin)
    assert run(twin, "--check")[0] == 0


@pytest.mark.parametrize("gone, named", [("draft_range_m_s", "draft_m_s"), ("balloon_diameter_range_in", "balloon_diameter_in")])
def test_a_guess_that_steers_a_flight_needs_a_low_and_a_high(twin, gone, named):
    edit(twin, **{gone: None})
    written(twin)
    code, said = run(twin, "--check")
    assert code == 1 and named in said and "low and high" in said
    edit(twin, **{named: {"status": "MEASURED"}})
    written(twin)
    assert run(twin, "--check")[0] == 0


@pytest.mark.parametrize("old, new, named", [("STOP_MM = 450", "STOP_MM = 500", "stop_mm"), ("fwd *= 0.3f", "fwd *= 0.4f", "slow_share")])
def test_a_chosen_number_has_to_be_the_one_in_her_chip(twin, old, new, named):
    swap(twin / CHIP, old, new)
    code, said = run(twin, "--check")
    assert code == 1 and named in said and "belfy_pico.ino" in said


@pytest.mark.parametrize("file", ["real_body.py", "fast.py"])
@pytest.mark.parametrize("line, named", [("FLAP_SWING, FLAP_ARM = {}, 0.54", "flap_swing_m_s"), ("FLAP_CURVE_RANGE = (1.0, {})", "flap_curve_range")])
def test_a_number_typed_in_the_code_cannot_disagree(twin, file, line, named):
    path = twin / HOME / file
    code = path.read_text(encoding="utf-8")
    right = {"flap_swing_m_s": 0.39, "flap_curve_range": 2.0}[named]
    path.write_text(f"{code}\n{line.format(right)}\n", encoding="utf-8")
    assert run(twin, "--check")[0] == 0
    path.write_text(f"{code}\n{line.format(9.5)}\n", encoding="utf-8")
    code, said = run(twin, "--check")
    assert code == 1 and named in said and file in said


def test_the_fingerprint_follows_her_numbers_and_not_the_words(twin):
    def mark():
        return written(twin).split("Fingerprint: `")[1].split("`")[0]

    first = mark()
    edit(twin, lift_g={"source": "other words"})
    assert mark() == first
    edit(twin, lift_g={"value": 68.0})
    assert mark() != first


@pytest.mark.parametrize("still, flapping, said", [(0.81, 0.90, "No."), (0.60, 0.90, "Only with her flaps still."), (0.55, 0.65, "Yes.")])
def test_the_page_works_out_if_she_fits_through_a_door(twin, still, flapping, said):
    edit(twin, width_still_m={"value": still}, width_flapping_m={"value": flapping})
    assert f"Does she fit through a door? {said}" in written(twin)


def test_the_page_shows_where_two_sums_disagree():
    page = (HERE / "BLUEPRINT.md").read_text(encoding="utf-8")
    told = page.split("## Where our own sums disagree")[1].split("\n## ")[0]
    assert all(word in told for word in ("`top_speed_m_s`", "0.14", "0.047", "`turn_rate_rad_s`", "0.48"))
