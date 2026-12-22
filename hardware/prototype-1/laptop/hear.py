"""Hears a call or a clap: a sound much louder than the room. Kept apart from the mic so it can be tested."""

RATIO = 5.0       # this many times louder than the room
MIN_LEVEL = 0.02  # and at least this loud (0..1 scale)
GAP_S = 2.0       # ignore more calls for this long after one


class Ears:
    def __init__(self):
        self.room = None
        self.last_call = -1e9

    def hear(self, level, now):
        """Takes one loudness reading (0..1). True when it counts as a call."""
        if self.room is None:
            self.room = level
            return False
        loud = level > MIN_LEVEL and level > self.room * RATIO
        if loud and now - self.last_call > GAP_S:
            self.last_call = now
            return True
        if not loud:
            self.room = self.room * 0.98 + level * 0.02  # slowly learn how loud the room is
        return False
