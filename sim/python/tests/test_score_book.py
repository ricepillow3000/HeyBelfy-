import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import score_book

ARMS = "ARMS = dict(calm=dict(air=0), windy=dict(air=9), extra=dict(air=1), more=dict(air=2), fourth=dict(air=3), proof=dict(air=4), quiet=dict(air=0))\n"
PRACTISE = """import argparse
from bodies import ARMS
import trainer
if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("seed", type=int)
    ask.add_argument("--tries", type=float, default=12)
    ask.add_argument("--name", default="windy")
    said = ask.parse_args()
    trainer.go(ARMS.get(said.name, {}), said.seed, said.tries)
"""


@pytest.fixture
def sim(tmp_path, monkeypatch):
    body = tmp_path / "code" / "real_body"
    body.mkdir(parents=True)
    (body / "fast.py").write_text("DRAG = 1\n")
    (body / "body.json").write_text('{"mass": {"value": 2, "source": "a guess I wrote down"}}')
    (tmp_path / "trainer.py").write_text("import fast\nREACH = 0.95\ndef go(arm, seed, tries):\n    return fast.DRAG\n")
    (tmp_path / "bodies.py").write_text(ARMS)
    (tmp_path / "practise_toy.py").write_text(PRACTISE)
    (tmp_path / "score.py").write_text("from bodies import ARMS\nprint(ARMS)\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(score_book, "BOOK", tmp_path / "book.json")
    score_book.BOOK.write_text('{"worlds": {}, "ideas": [], "best": {}}')
    assert run("world", "one", "--changed", "the first one", "--job", "practise_toy.py", "1") == 0
    return tmp_path


def run(*words):
    return score_book.main([str(w) for w in words])


def add(idea, *more, world="one", belief="", line="0.30 rooms or more"):
    return run("add", idea, world, "--change", f"try {idea}", "--pass-line", line, "--seeds", 1, 2, "--belief", belief or f"{idea} helps", *more)


def practise(idea, seed=1, *more):
    return run("check", "practise_toy.py", seed, "--name", idea, *more)


def settle(idea, verdict, scores=(0.1, 0.2), world="one", trips="same trips"):
    for seed, points in enumerate(scores, 1):
        assert run("score", idea, world, seed, points, "--trips", trips) == 0
    return run("settle", idea, world, verdict, "--reason", "she hit walls", "--proof", "a log")


def fail(idea, **more):
    assert add(idea, **more) == 0
    assert practise(idea) == 0
    assert settle(idea, "failed") == 0


def new_physics(sim):
    (sim / "code" / "real_body" / "fast.py").write_text("DRAG = 7\n")


def row(idea, world="one"):
    return next(r for r in json.loads(score_book.BOOK.read_text())["ideas"] if (r["idea"], r["world"]) == (idea, world))


def test_practice_needs_a_row_with_a_pass_line_first(sim, capsys):
    assert practise("calm") != 0
    assert "pass line" in capsys.readouterr().err
    assert add("calm", line=" ") != 0
    assert add("calm") == 0
    assert practise("calm") == 0


def test_an_open_idea_runs_only_its_planned_seeds(sim):
    assert add("calm") == 0
    assert practise("calm", 1) == practise("calm", 2) == 0
    assert practise("calm", 3) != 0


def test_a_failed_idea_cant_run_again_and_the_message_says_why(sim, capsys):
    fail("calm")
    assert practise("calm", 2) != 0
    said = capsys.readouterr().err
    for part in ("calm", "0.1", "0.2", "0.30 rooms or more", "she hit walls", "come back"):
        assert part in said
    assert add("calm", "--what-changed", "nothing really") != 0
    assert run("settle", "calm", "one", "passed", "--reason", "x", "--proof", "x") != 0


@pytest.mark.parametrize("disguise", ["name only", "comments and spaces", "a default said out loud", "a name the table doesn't know"])
def test_the_same_recipe_under_a_new_name_is_refused(sim, capsys, disguise):
    old, new, more = "calm", "quiet", ()
    if disguise == "comments and spaces":
        (sim / "trainer.py").write_text('"""New!"""\n# a note\n' + (sim / "trainer.py").read_text().replace("0.95", "0.950"))
    if disguise == "a default said out loud":
        more = ("--tries", "12.0")
    if disguise == "a name the table doesn't know":
        (sim / "bodies.py").write_text(ARMS.replace("windy=dict(air=9)", "windy={}"))
        old, new = "windy", "brand_new"
    fail(old)
    assert add(new) == 0
    assert practise(new, 1, *more) != 0
    assert old in capsys.readouterr().err


def test_a_real_change_to_the_recipe_may_run_under_a_new_name(sim):
    fail("calm")
    (sim / "trainer.py").write_text((sim / "trainer.py").read_text().replace("0.95", "0.99"))
    assert add("quiet") == 0
    assert practise("quiet") == 0


def test_picking_the_arm_with_another_setting_is_still_the_same_world(sim):
    picks = PRACTISE.replace("ARMS.get(said.name, {})", "ARMS[said.air]").replace("    said =", "    ask.add_argument('--air', default='calm')\n    said =")
    (sim / "practise_picks.py").write_text(picks)
    assert add("noted") == 0
    assert run("check", "practise_picks.py", 1, "--name", "noted", "--air", "windy") == 0


def test_a_failure_may_come_back_only_when_the_physics_changed_and_the_row_says_what(sim, capsys):
    fail("calm")
    (sim / "code" / "real_body" / "body.json").write_text('{"mass": {"value": 2, "source": "the same guess in new words"}}')
    assert practise("calm") != 0
    new_physics(sim)
    assert practise("calm") != 0
    assert "world" in capsys.readouterr().err
    assert run("world", "two", "--changed", "drag was measured", "--job", "practise_toy.py", "1") == 0
    assert add("calm", world="two") != 0
    assert add("calm", "--what-changed", "drag was measured", world="two") == 0
    assert practise("calm") == 0
    assert row("calm")["verdict"] == "failed"


def test_an_old_failure_cant_slip_into_a_new_world_under_a_new_name(sim, capsys):
    fail("calm")
    new_physics(sim)
    assert run("world", "two", "--changed", "drag was measured", "--job", "practise_toy.py", "1") == 0
    assert add("quiet", world="two") == 0
    assert practise("quiet") != 0
    assert "calm" in capsys.readouterr().err


def test_a_broken_simulator_makes_its_failures_void_and_takes_no_more_practice(sim, capsys):
    fail("calm")
    assert run("void", "one", "--reason", "she turned too slowly") == 0
    assert row("calm")["verdict"] == "void"
    assert row("calm")["runs"][0]["score"] == 0.1
    assert practise("calm") != 0
    assert "she turned too slowly" in capsys.readouterr().err
    assert add("windy") != 0
    new_physics(sim)
    assert run("world", "two", "--changed", "turning fixed", "--job", "practise_toy.py", "1") == 0
    assert add("calm", "--what-changed", "turning fixed", world="two") == 0
    assert practise("calm") == 0


def test_a_replaced_world_keeps_its_scores_but_takes_no_new_practice(sim, capsys):
    fail("calm")
    assert add("quiet") == add("windy") == 0
    assert practise("windy") == 0
    assert run("replace", "one", "--reason", "drag was too strong") == 0
    assert practise("windy", 2) != 0
    assert "drag was too strong" in capsys.readouterr().err
    assert add("extra") != 0
    assert row("calm")["verdict"] == "failed"
    assert settle("windy", "failed") == 0


def test_a_new_way_to_work_out_her_push_is_a_new_world_but_a_new_arm_is_not(sim, capsys):
    assert add("calm") == 0
    (sim / "bodies.py").write_text(ARMS.replace("calm=", "spare=dict(air=8), calm="))
    assert practise("calm") == 0
    (sim / "bodies.py").write_text(ARMS + "def push(speed):\n    return speed * 2\n")
    assert practise("calm") != 0
    assert "body and physics" in capsys.readouterr().err


def test_only_a_passed_brain_that_wins_on_the_same_trips_becomes_the_best(sim):
    brains = {}
    for idea, verdict, scores, trips in (("calm", "passed", (0.4, 0.5), "A"), ("windy", "passed", (0.45, 0.6), "A"), ("extra", "passed", (0.9, 0.9), "B"), ("more", "failed", (0.9, 0.9), "A")):
        assert add(idea) == 0
        assert settle(idea, verdict, scores, trips=trips) == 0
        brains[idea] = sim / f"p_{idea}.json"
        brains[idea].write_text(idea)

    def crown(idea, seed, brain=None):
        return run("best", idea, "one", seed, brain or brains[idea])

    def best():
        return json.loads(score_book.BOOK.read_text())["best"]["one"]

    assert crown("calm", 2) == 0
    for loser in (("windy", 1), ("extra", 1), ("more", 1), ("windy", 2, brains["calm"]), ("windy", 2, sim / "gone.json")):
        assert crown(*loser) != 0
        assert best()["idea"] == "calm"
    assert crown("windy", 2) == 0
    assert (best()["idea"], best()["score"]) == ("windy", 0.6)
    assert [old["idea"] for old in best()["before"]] == ["calm"]
    assert brains["calm"].read_text() == "calm"


def test_a_pass_needs_every_planned_seed(sim):
    assert add("calm") == 0
    assert run("score", "calm", "one", 1, 0.9, "--trips", "A") == 0
    assert run("score", "calm", "one", 1, 0.99, "--trips", "A") != 0
    assert run("settle", "calm", "one", "passed", "--reason", "good", "--proof", "log") != 0


def test_after_three_failures_on_one_belief_the_belief_gets_tested_first(sim, capsys):
    for idea in ("calm", "windy", "extra"):
        fail(idea, belief="Wind is the cause")
    assert add("more", belief="wind is  the cause") == 0
    assert practise("more") != 0
    said = capsys.readouterr().err
    assert all(idea in said for idea in ("calm", "windy", "extra"))
    assert add("fourth", belief="she can't see doors") == 0
    assert practise("fourth") == 0
    assert add("proof", "--tests-belief", belief="wind is the cause") == 0
    assert practise("proof") == 0
    assert practise("more") != 0
    assert settle("proof", "passed", (0.5, 0.6)) == 0
    assert practise("more") == 0


def test_scoring_and_tests_pass_freely_even_without_a_book(sim):
    score_book.BOOK.unlink()
    assert run("check", "score.py", "calm_1") == 0
    assert run("check", "-m", "pytest", "-q", "test_practise_toy.py") == 0
    assert run("check", "practise_toy.py", "1") != 0


def test_practice_under_another_file_name_is_still_practice(sim):
    (sim / "go.py").write_text(PRACTISE.replace("trainer.go", "trainer.learn"))
    assert run("check", "go.py", "1", "--name", "calm") != 0
    (sim / "practise_blind.py").write_text("import trainer\ntrainer.go({}, 1, 1)\n")
    assert run("check", "practise_blind.py") != 0


def test_many_jobs_writing_at_once_lose_no_row(sim):
    home = sim / "at_once"
    home.mkdir()
    shutil.copy(Path(score_book.__file__), home)
    shutil.copy(score_book.BOOK, home / "score_book.json")
    jobs = [subprocess.Popen([sys.executable, home / "score_book.py", "add", f"idea{n}", "one", "--change", "c", "--pass-line", "p", "--seeds", "1", "--belief", "b"]) for n in range(12)]
    assert [job.wait() for job in jobs] == [0] * 12
    assert len(json.loads((home / "score_book.json").read_text())["ideas"]) == 12


def test_the_real_book_says_calm_failed_and_the_broken_simulators_are_void():
    book = json.loads(Path(score_book.__file__).with_name("score_book.json").read_text(encoding="utf-8"))
    broken = {name for name, world in book["worlds"].items() if world["broken"]}
    assert broken and {r["verdict"] for r in book["ideas"] if r["world"] in broken} == {"void"}
    assert "failed" in {r["verdict"] for r in book["ideas"] if r["idea"] == "calm" and r["world"] not in broken}
    for r in book["ideas"]:
        assert set(r) == {"idea", "change", "world", "recipes", "pass_line", "seeds", "belief", "tests_belief", "what_changed", "runs", "verdict", "reason", "proof"}
        assert r["verdict"] in ("open", "passed", "failed", "void")
