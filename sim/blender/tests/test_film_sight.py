import json

import homes
from test_film_scene import LEVEL, ROOT, SEED, blender, real_kit

REAL_LOG = ROOT / "sim" / "runs" / "film" / "fly2000.json"


def test_the_camera_sees_the_nest_and_belfy_on_every_step_near_the_nest(tmp_path):
    assert REAL_LOG.exists(), f"the real flight is missing: make it into {REAL_LOG}"
    done, _ = blender(tmp_path, real_kit(tmp_path), log=REAL_LOG)
    line = next(x for x in done.stdout.splitlines() if x.startswith("SCENE "))
    seen = json.loads(line[len("SCENE "):])["sight"]
    assert seen, "no step is within 1 m of the nest"
    blocked = [(s["step"], "nest", s["nest"]) for s in seen if not s["nest_ok"]] + [(s["step"], "belfy", s["belfy"]) for s in seen if not s["belfy_ok"]]
    assert not blocked, f"something blocks the camera: {blocked}"


def test_fixture_flight_that_ends_far_outside_the_east_wall_is_refused_when_no_angle_sees_the_nest(tmp_path):
    assert REAL_LOG.exists(), f"the real flight is missing: make it into {REAL_LOG}"
    home = homes.make_home(SEED, LEVEL)
    nest, outside = home["nest"], home["size"][0] + 10
    flight = json.loads(REAL_LOG.read_text())
    for step in flight["steps"]:
        step[:2] = (outside, nest[1])
    flight["steps"][30][:2] = (nest[0] + 0.5, nest[1])
    log = tmp_path / "fixture_only.json"
    log.write_text(json.dumps(flight))
    done, _ = blender(tmp_path, real_kit(tmp_path), check=False, log=log)
    assert done.returncode != 0
    assert "no camera angle sees" in done.stderr + done.stdout
    assert "WallE" in done.stderr + done.stdout
