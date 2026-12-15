import gate
import rung


def write(path, lesson, attempt, seed, passed, started=False):
    gate.log_line(path, lesson=lesson, seed=seed, attempt_id=attempt, passed=passed, started=started)


def test_three_passed_seeds_in_one_attempt_print_rung_passed(tmp_path):
    path = tmp_path / "exams.jsonl"
    for seed in (0, 1, 2):
        write(path, "easy", "easy@abc", seed, False, started=True)
    for seed in (2, 0, 1):
        write(path, "easy", "easy@abc", seed, True)
    out = rung.report("easy", path)
    assert "RUNG PASSED: easy attempt easy@abc, set passed=True in lessons.py" in out


def test_one_failed_seed_is_not_a_rung(tmp_path):
    path = tmp_path / "exams.jsonl"
    for seed, passed in ((1, True), (0, True), (2, False)):
        write(path, "easy", "easy@abc", seed, passed)
    out = rung.report("easy", path)
    assert "RUNG PASSED" not in out
    assert "attempt easy@abc: seeds passed so far [0, 1]" in out


def test_other_lessons_and_older_attempts_do_not_count(tmp_path):
    path = tmp_path / "exams.jsonl"
    write(path, "easy", "easy@old", 0, True)
    write(path, "hard", "hard@abc", 1, True)
    write(path, "easy", "easy@new", 2, True)
    write(path, "easy", "easy@new", 1, True)
    assert "RUNG PASSED" not in rung.report("easy", path)


def test_only_the_asked_lessons_seeds_count_and_lines_without_an_attempt_are_ignored(tmp_path):
    path = tmp_path / "exams.jsonl"
    write(path, "easy", "shared@1", 0, True)
    write(path, "easy", "shared@1", 1, True)
    write(path, "hard", "shared@1", 2, True)
    gate.log_line(path, lesson="easy", seed=2, passed=True)
    out = rung.report("easy", path)
    assert "RUNG PASSED" not in out
    assert "attempt shared@1: seeds passed so far [0, 1]" in out
