import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import count_zeros
from test_pretend_pico import CALM, Bench


@pytest.fixture
def counted(capsys):
    def run(**mess):
        b, asked = Bench(mess={**CALM, **mess}, place=((2.0, 2.0), 0.0)), []
        answer = b.pico.answer

        def a_reading_later(path, args):
            asked.append(path)
            b.run(40)
            return answer(path, args)
        b.pico.answer = a_reading_later
        count_zeros.main(["--ip", b.url.removeprefix("http://"), "--minutes", "0.05"])
        b.server.shutdown()
        assert set(asked) == {"/status"} and b.pico.mode == "idle"
        return capsys.readouterr().out
    return run


def test_it_counts_the_broken_readings_and_only_ever_asks_for_her_status(counted):
    said = counted(sensor_broken_rate=0.5)
    share = float(re.search(r"front: \d+ looks, \d+ zeros \(([\d.]+)%\)", said)[1])
    assert 20 < share < 80, said


def test_no_broken_readings_says_how_rare_they_could_still_be(counted):
    said = counted()
    looks, under = re.search(r"front: (\d+) looks, 0 zeros, so very likely under ([\d.]+)%", said).groups()
    assert float(under) == pytest.approx(300 / min(int(looks), 75), abs=0.01)


def test_a_sensor_that_is_not_plugged_in_is_named_and_not_counted(counted):
    assert "left: not answering, so not counted" in counted(left_present=False)


def test_a_sensor_that_only_sends_broken_readings_is_all_zeros(counted):
    assert re.search(r"front: (\d+) looks, \1 zeros \(100\.00%\)", counted(sensor_broken_rate=1.0))


def test_no_answer_from_her_says_so(capsys):
    count_zeros.main(["--ip", "127.0.0.1:1", "--minutes", "0.001"])
    assert "No answer from Belfy" in capsys.readouterr().out
