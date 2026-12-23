import io
import json
import random

import pytest
import sim_brain
from sim_brain import Body, Pilot

CASES = 1500
SENSORS = {"good": [1, 1], "no_front": [0, 1], "no_left": [1, 0], "none": [0, 0]}
LOST = ("lost", "garbled")


class Stage:
    """One made-up flight: what each look gives, which moves get lost, and the moment John presses STOP."""

    def __init__(self, seed):
        dice = random.Random(seed)
        self.dice, self.one_eye = dice, dice.random() < 0.5
        self.looks = [dice.choice(["good"] * 5 + [*SENSORS, *LOST]) for _ in range(dice.randint(1, 12))]
        self.stop_at = dice.randint(1, len(self.looks)), dice.choice(["look", "think", "send"])
        self.now, self.story, self.lost_tries = 0, [], 0
        self.pilot = Pilot(Body("pretend"), flaps=True, tick=0, one_eye=self.one_eye)

    def stop_if(self, moment):
        if (self.now, moment) == self.stop_at and not self.pilot.closing.is_set():
            self.pilot.closing.set()
            self.story.append("STOP")

    def urlopen(self, url, timeout):
        if "/cmd" in url:
            self.story.append(url.split("go=")[1])
            self.stop_if("send")
            if self.dice.random() < 0.2:
                self.story.append("unheard")
                raise OSError("lost")
            return io.BytesIO(b"{}")
        if self.lost_tries == 1:
            self.lost_tries = 0
            raise OSError("lost")
        self.now += 1
        if self.now > len(self.looks):
            self.pilot.closing.set()
            raise OSError("the flight is over")
        look = self.looks[self.now - 1]
        self.story.append(look)
        self.stop_if("look")
        if look == "lost":
            self.lost_tries = 1
            raise OSError("lost")
        if look == "garbled":
            return io.BytesIO(b'{"mode": "man')
        return io.BytesIO(json.dumps({"mode": "manual", "forward_mm": self.dice.randint(20, 9999), "angled_mm": self.dice.randint(20, 9999),
                                      "tof_ok": SENSORS[look]}).encode())

    def reset(self):
        pass

    def observe(self, look):
        return look

    def pick(self, look):
        self.stop_if("think")
        return self.dice.randint(1, 4)


def broken_rule(story, one_eye):
    look, left_worked, stopped = None, False, False
    for said in story:
        if said == "STOP":
            stopped = True
        elif said in SENSORS or said in LOST:
            look = said
            left_worked = left_worked or said in ("good", "no_front")
        elif said not in ("stop", "unheard"):
            if stopped:
                return f"'{said}' went out after STOP"
            if look != "good" and not (look == "no_left" and one_eye and not left_worked):
                return f"'{said}' went out after a {look} look"
    if story[-2:] == ["stop", "unheard"] and story[-4:-2] != ["stop", "unheard"]:
        return "the last stop got lost and was not sent again"
    return None if story[-1] == "stop" or story[-2:] == ["stop", "unheard"] else "she was not told to stop at the end"


def test_no_move_goes_out_after_a_bad_look_or_stop(monkeypatch, tmp_path):
    broken, moves = [], 0
    for seed in range(10000, 10000 + CASES):
        stage = Stage(seed)
        monkeypatch.setattr(sim_brain.urllib.request, "urlopen", stage.urlopen)
        stage.pilot.fly_until_closed(stage, tmp_path / "trip.log")
        moves += len(set(stage.story) & {"forward", "back", "left", "right"})
        if why := broken_rule(stage.story, stage.one_eye):
            broken.append((len(stage.story), seed, why, stage.story))
    assert moves > CASES / 2
    if broken:
        _, seed, why, story = min(broken)
        pytest.fail(f"{len(broken)} of {CASES} flights broke the rule. Shortest is seed {seed}: {why}. {' > '.join(story)}")
