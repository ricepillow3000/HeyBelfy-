import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

from chirp_fft import main, measure
from pretend_pico import CHIRP, write_wav


@pytest.mark.parametrize("tune", [CHIRP, ((1000, 30), (3100, 70), (1500, 45))])
def test_the_fft_reads_back_each_tone_without_being_told_what_to_look_for(tmp_path, tune):
    path = tmp_path / "tune.wav"
    write_wav(path, tune)
    heard = measure(path)
    assert len(heard) == len(tune)
    for (hz, ms), (got_hz, got_ms) in zip(tune, heard):
        assert got_hz == pytest.approx(hz, rel=0.002)
        assert got_ms == pytest.approx(ms, abs=3)


def test_it_checks_each_tone_against_the_ino_and_passes_her_chirp(tmp_path, capsys):
    path = tmp_path / "chirp.wav"
    write_wav(path, CHIRP)
    main([str(path)])
    out = capsys.readouterr().out
    assert out.count("ok") == len(CHIRP) and "belfy_pico.ino" in out


@pytest.mark.parametrize("tune", [
    tuple((hz * 1.03, ms) for hz, ms in CHIRP),
    tuple((hz, ms + 25) for hz, ms in CHIRP),
    tuple((hz, ms - 6) for hz, ms in CHIRP),
    CHIRP[:-1],
])
def test_a_tune_off_pitch_too_long_too_short_or_missing_a_tone_fails(tmp_path, capsys, tune):
    path = tmp_path / "wrong.wav"
    write_wav(path, tune)
    with pytest.raises(SystemExit):
        main([str(path)])
    assert "NOT ok" in capsys.readouterr().out
