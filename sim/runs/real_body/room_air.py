"""Air that turns at the walls (RealBodyEnv's swirl=True). The normal draft is one straight wind that blows through every wall.
Real air can't, so here each room has its own slow swirl. The shape is a guess: nobody measured the air in a home this way for us.
A swirl is a few smooth whirls added up. Each is flat against all 4 walls, and each grows, dies and turns around every 30 to 120 s.
Its speed is set so that, over a trip and over every spot she can be in that room, it averages the draft's speed."""
import numpy as np

WHIRLS = np.arange(1, 3)
TURN_S = 30, 120
TRIP_S = 180
MIDDLES = (np.arange(15) + 0.5) / 15


class RoomAir:
    def __init__(self, rooms, speed, dice, body_r):
        self.rooms = np.array(rooms, float)
        shape = (len(self.rooms), len(WHIRLS), len(WHIRLS))
        self.push, self.turn_s, self.begin = dice.normal(size=shape), dice.uniform(*TURN_S, shape), dice.uniform(0, 2 * np.pi, shape)
        for k, (x0, y0, x1, y1) in enumerate(self.rooms):
            x, y, t = np.meshgrid(*(low + (high - low) * MIDDLES for low, high in ((x0 + body_r, x1 - body_r), (y0 + body_r, y1 - body_r), (0, TRIP_S))))
            self.push[k] *= speed / np.hypot(*self._swirl(k, x.ravel(), y.ravel(), t.ravel())).mean()

    def _swirl(self, k, x, y, t):
        x0, y0, x1, y1 = self.rooms[k]
        across, along = np.pi * WHIRLS / (x1 - x0), np.pi * WHIRLS / (y1 - y0)
        a, b = np.multiply.outer(x - x0, across), np.multiply.outer(y - y0, along)
        now = self.push[k] * np.cos(2 * np.pi * np.multiply.outer(t, 1 / self.turn_s[k]) + self.begin[k])
        return (np.einsum("...ij,...i,...j,j->...", now, np.sin(a), np.cos(b), along),
                -np.einsum("...ij,...i,...j,i->...", now, np.cos(a), np.sin(b), across))

    def wind(self, spot, t):
        """The air's speed (m/s) along x and y at this spot. In a doorway it is still."""
        for k, (x0, y0, x1, y1) in enumerate(self.rooms):
            if x0 <= spot[0] <= x1 and y0 <= spot[1] <= y1:
                return self._swirl(k, spot[0], spot[1], t)
        return 0.0, 0.0

    def draft(self, spot, t):
        """The same wind in the shape of RealBodyEnv's draft: speed, direction, and no wandering."""
        x, y = self.wind(spot, t)
        return float(np.hypot(x, y)), float(np.arctan2(y, x)), np.full(2, np.inf), np.zeros(2)
