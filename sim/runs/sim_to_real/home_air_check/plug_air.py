"""Puts the lines from HOMES.md, "How to plug it in", into a copy of john/race-ground at 04bb912. Copy home_air.py into its sim/runs/real_body too.
Run: python plug_air.py COPY"""
import pathlib, sys
B = pathlib.Path(sys.argv[1]) / "sim/runs/real_body"
def swap(name, pairs):
    p = B / name; raw = p.read_bytes(); nl = b"\r\n" if b"\r\n" in raw else b"\n"; t = raw.replace(b"\r\n", b"\n").decode()
    for a, b in pairs:
        assert t.count(a) == 1, (name, t.count(a), a); t = t.replace(a, b)
    p.write_bytes(t.encode().replace(b"\n", nl))
swap("real_body.py", [
 ("from lidar import lidar\n", "import home_air\nfrom lidar import lidar\n"),
 ("body_path=None, like_chip=False):\n        \"\"\"shake", "body_path=None, like_chip=False, real_air=False):\n        \"\"\"shake"),
 ("self.sight, self.shake, self.physics, self.air = SEE_M, shake, self.nominal, air\n", "self.sight, self.shake, self.physics, self.air, self.real_air = SEE_M, shake, self.nominal, air, real_air\n"),
 ("        self.firmware, self.spin, self.ticks, self.clock =", "        self.waves = home_air.draw(rng.spawn(1)[0]) if self.real_air else np.zeros((0, 4))\n        self.firmware, self.spin, self.ticks, self.clock ="),
 ("        for k in range(SUBSTEPS):\n", "        if self.real_air:\n            self.blow = np.array(home_air.wind(*self.pos, self.radius, self.clock, self.draft[0], self.waves, self.room, self.boxes))\n        for k in range(SUBSTEPS):\n"),
 ("through_air = self.vel - speed * np.array([np.cos(angle), np.sin(angle)])\n", "through_air = self.vel - (self.blow if self.real_air else speed * np.array([np.cos(angle), np.sin(angle)]))\n")])
swap("fast.py", [
 ("import body\n", "import body\nimport home_air\n"),
 ("np.array([speed, start, *periods, *phases], float)", "np.array([speed, start, *periods, *phases, *self.waves.ravel()], float)"),
 ("    go, wait, quiet_s = float(move)", "    blow_x, blow_y = home_air.wind(px, py, r, clock, draft[0], draft[6:].reshape(-1, 4), room, boxes) if len(draft) > 6 else (0.0, 0.0)\n    go, wait, quiet_s = float(move)"),
 ("        ax, ay = vx - draft[0] * math.cos(angle), vy - draft[0] * math.sin(angle)\n",
  "        if len(draft) == 6:\n            blow_x, blow_y = draft[0] * math.cos(angle), draft[0] * math.sin(angle)\n        ax, ay = vx - blow_x, vy - blow_y\n")])
