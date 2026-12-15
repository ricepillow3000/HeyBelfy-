import json
import subprocess
import sys

WRITER = """
import sys
import gate
path, who = sys.argv[1], int(sys.argv[2])
print("ready", flush=True)
sys.stdin.readline()
for i in range(300):
    gate.log_line(path, lesson="hammer", seed=who, i=i, pad="x" * 600)
"""


def test_six_processes_never_tear_or_lose_a_line(tmp_path):
    path = tmp_path / "exams.jsonl"
    procs = [
        subprocess.Popen([sys.executable, "-c", WRITER, str(path), str(who)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        for who in range(6)
    ]
    assert [p.stdout.readline().strip() for p in procs] == ["ready"] * 6
    for p in procs:
        p.stdin.write("go\n")
        p.stdin.close()
    assert [p.wait() for p in procs] == [0] * 6
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1800
    assert all(json.loads(line)["lesson"] == "hammer" for line in lines)


HOLDER = """
import json
import sys
import gate
real_dumps = json.dumps
def held(*a, **k):
    print("held", flush=True)
    sys.stdin.readline()
    return real_dumps(*a, **k)
json.dumps = held
gate.log_line(sys.argv[1], lesson="easy", seed=1, attempt_id="easy@a", passed=True)
"""


def test_reading_the_log_works_while_another_process_is_writing(tmp_path):
    import gate
    import rung

    path = tmp_path / "exams.jsonl"
    gate.log_line(path, lesson="easy", seed=0, attempt_id="easy@a", passed=True)
    holder = subprocess.Popen([sys.executable, "-c", HOLDER, str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        assert len(path.read_text(encoding="utf-8").splitlines()) == 1
        assert "attempt easy@a: seeds passed so far [0]" in rung.report("easy", path)
    finally:
        holder.stdin.write("go\n")
        holder.stdin.close()
        assert holder.wait() == 0
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2
