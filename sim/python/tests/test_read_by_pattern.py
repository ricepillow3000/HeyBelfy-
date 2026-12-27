import importlib.util
import pathlib
import re
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
BODY = ROOT / "sim" / "runs" / "real_body"
sys.path[:0] = [str(BODY)]

import will_she_float

READ = pathlib.Path.read_text
INO = (ROOT / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino").read_text(encoding="utf-8")
NAMES = ("STOP_MM", "SLOW_MM", "ESCAPE_MS", "QUIET_MS", "FLIGHT_MS", "REST_MS", "HELLO_MS", "WANDER_SPEED", "RAMP_PER_S", "TOF_ANGLED_SIDE", "CHIRP_POWER", "LOW_BATT_V", "BATT_MIN_V", "BATT_MAX_V")


def twin_of(monkeypatch, ino):
    """The pretend Pico as it would load with this firmware."""
    monkeypatch.setattr(pathlib.Path, "read_text", lambda self, *a, **k: ino if self.name == "belfy_pico.ino" else READ(self, *a, **k))
    spec = importlib.util.spec_from_file_location("a_twin", BODY / "pretend_pico.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.undo()
    return module


def test_the_pretend_pico_reads_the_number_the_chip_runs_or_refuses(monkeypatch):
    for seed in range(10000, 10200):
        rng = np.random.default_rng(seed)
        name = str(rng.choice(NAMES))
        line = re.search(rf"^const \w+ {name} = (-?[\d.]+)(f?);", INO, re.M)
        old, new = line[0], line[0].replace(line[1], str(int(rng.integers(1, 5000))) + ".5" * bool(line[2]))
        edit = str(rng.choice(["new number", "old line kept as a note above", "old line kept as a note below", "renamed", "worked out"]))
        text = {"new number": new, "old line kept as a note above": f"// {old}\n{new}", "old line kept as a note below": f"{new}\n// {old}",
                "renamed": old.replace(name, f"{name}_NOW"), "worked out": new.replace(";", " * 2;")}[edit]
        case = f"seed {seed}, {edit}: {text!r}"
        if edit in ("renamed", "worked out"):
            with pytest.raises(KeyError):
                pytest.fail(f"{case} was read as {twin_of(monkeypatch, INO.replace(old, text)).TUNING.get(name)}")
        else:
            got, runs = twin_of(monkeypatch, INO.replace(old, text)).TUNING[name], float(re.search(r"= (-?[\d.]+)", new)[1])
            assert got == runs, f"{case}: the chip runs {runs}, the pretend one {got}"


def test_every_numbered_cut_is_in_the_table_or_the_list_is_refused():
    for seed in range(10000, 10500):
        rng = np.random.default_rng(seed)
        grams = [(int(a), int(a + b)) for a, b in rng.integers([1, 0], [20, 6], (rng.integers(1, 8), 2))]
        lines = [f"{k}. Take part {k} off. Saves about {low}{f' to {high}' if high > low else ''} g, if it helps." for k, (low, high) in enumerate(grams, 1)]
        odd = int(rng.integers(len(lines)))
        reworded = lines[odd].replace(*[("Saves about", "Saves"), ("Saves", "It saves"), (" g,", " grams,"), ("off. ", "off, ")][rng.integers(4)])
        notes = "## If it's too heavy, cut in this order\n\n{}\n\n## Next\n\n1. Not a cut.\n"
        assert [cut[1:] for cut in will_she_float.cuts(notes.format("\n".join(lines)))] == grams, f"seed {seed}: {lines}"
        changed = "\n".join([*lines[:odd], reworded, *lines[odd + 1:]])
        try:
            found = will_she_float.cuts(notes.format(changed))
        except ValueError:
            continue
        assert len(found) == len(lines), f"seed {seed}: {reworded!r} fell out of the table without a word"
