"""The face-lock rules, kept apart from the camera so they can be tested.

Belfy's firmware spins slowly after a clap (mode "search"). This decides what the
laptop tells her next, from where the face is in the picture.
"""

TURN_GAIN = 1.6     # how hard to turn toward a face that is off to the side
HOLD_M = 0.9        # closer than this: stop and just keep facing the person
LOST_S = 2.5        # face gone this long while approaching: go back to searching
TOP_SPEED = 0.6     # forward power when the face is dead ahead


def turn_for(bearing_sin):
    """Turn command, -1 left .. +1 right. Bearing is positive when the face is to Belfy's left."""
    return max(-1.0, min(1.0, -bearing_sin * TURN_GAIN))


class FaceLock:
    def __init__(self):
        self.last_seen = None
        self.last_x = 0.0

    def step(self, robot_mode, face, now):
        """Next command for /cmd as a dict, or None to say nothing.

        robot_mode: the "mode" from Belfy's /status.
        face: None, or (bearing_sin, meters) of the biggest face.
        """
        if robot_mode not in ("search", "approach"):
            return None  # idle or someone is driving by hand: stay out of the way
        if face is not None:
            bearing_sin, meters = face
            x = turn_for(bearing_sin)
            self.last_seen, self.last_x = now, x
            if meters <= HOLD_M:
                return {"go": "hold", "x": round(x, 2)}
            return {"go": "approach", "x": round(x, 2), "speed": round(TOP_SPEED * (1 - abs(x)), 2)}
        if robot_mode == "approach":
            if self.last_seen is None or now - self.last_seen > LOST_S:
                return {"go": "search"}
            return {"go": "hold", "x": round(self.last_x, 2)}  # turn toward where the face was
        return None  # still searching, the firmware keeps spinning
