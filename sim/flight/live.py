"""Belfy flying live in NVIDIA's Newton engine, in its own window. Nothing is recorded: her saved brain picks each move."""

import argparse
import math
import time

import newton
import numpy as np
import warp as wp

from belfy3d import (
    BEAT,
    DT,
    EYE,
    HERE,
    ROOM,
    SHARE,
    SWING,
    B,
    Belfys,
    Brain,
    R,
)
from scene import LOOKS, Scene
from two import BODIES, SEAL

PREVIEW = "Shape preview: she still flies like the round body"
MOVES = ("resting", "going forward", "backing up", "turning left", "turning right")
KNOBS = {
    "speed": ("Play speed (x real life)", 1, 30, 10),
    "air": ("Moving air (cm/s)", 0, 20, 0),
    "trim": ("Weight mistake (g, minus is heavy)", -1, 1, 0),
    "warm": ("Warmer air up high (C per m)", 0, 2, 0.5),
    "down": ("Sensor looks down (degrees)", 0, 20, 0),
}
DRAWN = (
    "The pink arrow points down at her. The purple line is where she has been. The green cross is the height she aims for. The see-through "
    "cone is her sensor: red is close, blue is far, grey is no reading. Near walls and the ceiling are left out, but she can still bump "
    "into them."
)
FINS = {
    "spare": "This is her two balloon seal pup: the two balloons she already has, one lying flat as her body and one leaning back as her head. Her side fins move with the round body's flippers, and fold back when they rest. Her hind flippers only trail. The wheel on a wire is only drawn, the simulator doesn't have it.",
}
SHAPE = (
    "In the picture: the seal pup, only drawn. Her sizes come from two.py, and nobody has built or flown her. {} "
    "Her sensor's cone is left out, because the simulator's sensor isn't at this nose. "
    "She can poke through walls and furniture. Pick another view above to see the round body she really flies as."
)
GUESSES = (
    "Without her chip's rules she never rests and her quick stroke is 25%. Her real chip stops her each minute and uses 35%, and "
    "this brain never practised that. Guesses, not measured: the furniture, warmer air up high, moving air (here it "
    "blows straight through walls), and her weight, drag and flipper grip. Design ideas, only drawn: her printed face, the thin struts and "
    "her flippers' seal shape (flat 22 by 15 cm in the simulator, drawn up to 19 cm wide). Rugs, books and handles are only looks. "
    "Her flippers can pass through furniture. The first build on paper differs: one 36 inch balloon and a sensor tipped 16.5 degrees down."
)


def turned(q, v):
    return np.array(wp.quat_rotate(wp.quat(*map(float, q)), wp.vec3(*map(float, v))))


class Show:
    def __init__(self, viewer, row, body="today"):
        self.viewer, self.row, self.asked, self.preview, self.her, self.parked = viewer, row, set(), FINS.get(body), BODIES[body](), math.radians(SEAL["parked"]) * (body == "spare")
        self.knob, self.chip, self.facts = {k: float(v[3]) for k, v in KNOBS.items()}, False, []
        self.near, self.framed, self.real, self.opened = 0, None, None, False
        self.proof = False
        viewer.renderer.set_title(f"{PREVIEW if self.preview else 'Belfy flight simulation'}, NVIDIA Newton")
        viewer.register_ui_callback(self.panel, "panel")
        self.begin()

    def panel(self, ui):
        ui.text_wrapped("Her own trained brain is flying her right now. Nothing is recorded. This is a simulation: the real Belfy has never flown.")
        if self.preview:
            ui.text_wrapped(f"{PREVIEW}.")
        facts = list(self.facts)
        if self.real is not None and self.real < 0.9 * self.knob["speed"]:
            facts.append(("Play speed", f"{self.real:.1f}x, the computer is busy"))
        for name, value in facts:
            ui.text(name)
            ui.same_line(110)
            ui.text(value)
        ui.separator()
        for word, near in (("Whole home", 0), ("Follow her", 1), ("See her face", 2)):
            if ui.radio_button(word, self.near == near):
                self.near, self.framed = near, None
            ui.same_line()
        ui.new_line()
        changed, self.proof = ui.checkbox("Show what the physics uses", self.proof)
        if changed:
            self.drawn = None
        for k, (label, low, high, _) in KNOBS.items():
            ui.text(label)
            _, self.knob[k] = ui.slider_float(f"##{k}", self.knob[k], low, high, "%.2f")
        _, self.chip = ui.checkbox("Her chip's rules (35% stroke, 5 s rests)", self.chip)
        self.asked |= {word for word in ("Push her", "Next home", "Start again") if ui.button(word)}
        ui.separator()
        ui.text_wrapped(SHAPE.format(self.preview) if self.preview else DRAWN)
        if not self.preview:
            ui.separator()
            ui.text_wrapped(GUESSES)

    def begin(self):
        self.crew = Belfys([self.row], furniture=1)
        self.brain = Brain(HERE / "p_mega-still_1.json", 1)
        self.place, self.drawn = self.crew.places()[0], None
        self.trail, self.move, self.look = [self.place[:3]], np.zeros(1, int), 0
        model, self.aim = self.crew.model, float(self.crew.aim.numpy()[0])
        hers = model.shape_body.numpy() >= 0
        model.shape_opacity.assign(np.where(hers, 0.3, 0).astype(np.float32))
        model.shape_color.assign(np.tile(np.float32(LOOKS["proof"][0]), (len(hers), 1)))
        self.viewer.set_model(model)
        self.viewer.show_visual, self.framed, self.fresh = False, None, True
        self.scene = Scene(self.viewer, self.crew.home[0], model, self.crew.boxes[0], self.crew.things[0], self.her)

    def knobs(self):
        crew = self.crew
        crew.air = self.knob["air"] / 100
        crew.set(self.knob["trim"], self.knob["warm"], self.knob["down"], 0.35 if self.chip else B["share"])
        crew.rest = 5 if self.chip else B["rest"]
        asked, self.asked = self.asked, set()
        if "Push her" in asked:
            speed = crew.now.body_qd.numpy()
            speed[0, :3] += turned(crew.places()[0, 3:], (0.0, 0.25, 0.05))
            crew.now.body_qd.assign(speed)
        if asked & {"Next home", "Start again"}:
            self.row = (self.row + 7 * ("Next home" in asked)) % 1200
            self.begin()

    def fly(self):
        if self.look == 0:
            self.move = self.brain.think(self.crew.looks)
        self.crew.one_look(self.move)
        self.look = (self.look + 1) % 4
        self.place = self.crew.places()[0]
        self.trail.append(self.place[:3])

    def draw(self):
        viewer, at, q = self.viewer, self.place[:3], self.place[3:]
        viewer.begin_frame(self.crew.steps * DT)
        if self.drawn != (self.crew.steps, self.knob["down"], self.near):
            self.drawn = self.crew.steps, self.knob["down"], self.near
            self.move_her(at, q)
        shape = viewer.camera.width / viewer.camera.height
        if self.near:
            ahead = turned(q, (1, 0, 0))
            facing, face = math.atan2(ahead[1], ahead[0]), {"far": 2.1, "tilts": (8, 16, 26, 38, 52, 66, 82)}
            self.scene.follow(at, facing + math.pi * (self.near == 2), self.framed is None, **face if self.near == 2 else {})
        elif self.framed != shape:
            self.scene.overview()
        self.framed = shape
        self.scene.cut_away()
        panels = viewer.gui and viewer.gui.workspace
        if panels and self.fresh:
            panels.show_left &= self.opened
            panels._custom_tab_shown, self.opened, self.fresh = False, True, False
        viewer.end_frame()

    def move_her(self, at, q):
        crew, viewer, clock = self.crew, self.viewer, self.crew.steps * DT
        speed = crew.now.body_qd.numpy()[0]
        phase, share = clock * crew.knob[BEAT] % 1, crew.knob[SHARE]
        saw = 1 - 2 * phase / share if phase < share else -1 + 2 * (phase - share) / (1 - share)
        whole = wp.quat(*map(float, q))
        self.scene.physics(self.proof, at, whole)
        viewer.log_state(crew.now)
        for name, (spot, _, axis) in self.her.items():
            power = (crew.left if name.startswith("left") else crew.right)[0]
            swing = wp.quat_from_axis_angle(wp.vec3(*map(float, axis)), float(SWING * power * saw + self.parked * max(0, 1 - abs(power) / 0.2))) if axis is not None else wp.quat_identity()
            self.scene.place(name, [(at + turned(q, spot), whole * swing)])
        self.scene.place("marker", [((at[0], at[1], ROOM), wp.quat_identity())], float(self.near == 0))
        front, dip = float(crew.front[0]), math.radians(self.knob["down"])
        sees = 0 < front < 3
        color = (0.82, 0.36, 0.22) if sees and front < 0.9 else (0.16, 0.5, 0.58) if sees else (0.5, 0.56, 0.62)
        eye = wp.vec3(*map(float, at + turned(q, (R, 0, EYE))))
        self.scene.beam(eye, whole * wp.quat_from_axis_angle(wp.vec3(0.0, 1.0, 0.0), dip), 0.0 if self.preview else front if sees else 3.0, color, self.trail, self.aim)
        up = turned(q, (0, 0, 1))
        nod, fast = math.degrees(math.acos(min(1.0, up[2]))), float(np.hypot(*speed[:2]) * 100)
        for name, value in (("Height, m", at[2]), ("Speed, cm a second", fast), ("Nod, degrees", nod), ("Front sensor, m (3 is no reading)", min(front, 3.0) if sees else 3.0)):
            viewer.log_scalar(name, float(value))
        doing = "resting, her chip says so" if crew.tired()[0] else "backing away from a wall" if crew.escape[0] > 0 else MOVES[int(self.move[0])]
        found, all_rooms = 1 + int(crew.rooms[0]), int(crew.home[0, 6])
        self.facts = [
            ("Time in air", f"{int(clock) // 60} min {int(clock) % 60:02d} s"),
            ("Rooms seen", f"{found} of {all_rooms}"),
            ("Doing", doing),
            ("Speed", f"{fast:.1f} cm/s"),
            ("Height", f"{at[2]:.2f} m, aiming for {self.aim:.2f} m"),
            ("Nod", f"{nod:.1f} degrees"),
            ("Front sensor", f"{front:.2f} m" if sees else "no reading, too dark or too far"),
            ("Home", f"{self.row + 1} of 1,200"),
        ]


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("--row", type=int, default=0)
    ask.add_argument("--body", choices=BODIES, default="today")
    said = ask.parse_args()
    show = Show(newton.viewer.ViewerGL(width=1600, height=900, vsync=True), said.row, said.body)
    owed, before, flown, since = 0.0, time.perf_counter(), 0, time.perf_counter()
    while show.viewer.is_running():
        now = time.perf_counter()
        owed, before = owed + (now - before) * show.knob["speed"], now
        show.knobs()
        if show.viewer.should_step():
            while owed >= 3 * DT and time.perf_counter() < now + 0.01:
                show.fly()
                owed, flown = owed - 3 * DT, flown + 3 * DT
        owed %= 3 * DT
        if now - since > 1:
            show.real, flown, since = flown / (now - since) if flown else None, 0, now
        show.draw()


if __name__ == "__main__":
    main()
