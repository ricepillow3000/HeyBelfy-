"""The twin check's made-up room, so the pretend Pico and her real code see the same thing at the same moment.

Its clock starts at the first request she hears. FRONT_MM is what her front sensor reads from each second on: open
room, then someone walks up to her while she wanders, while she's idle and while she's held forward. Her left sensor
sees open air. Readings are exact, with no noise or dropouts, so both twins get the very same ones.

    python pretend_pico.py --room        python wasm_pico.py --room
"""

VALID, SIGNAL_FAIL = 0, 2
FRONT_MM = ((0.0, 1500), (12.5, 700), (13.0, 300), (13.6, 1500), (16.0, 300), (16.6, 1500), (21.1, 300), (21.7, 1500))


class Room:
    def __init__(self, clock):
        self.clock, self.start = clock, None

    def heard(self):
        if self.start is None:
            self.start = self.clock()

    def reading(self, i):
        if i:
            return 0, SIGNAL_FAIL
        seconds = 0.0 if self.start is None else (self.clock() - self.start) / 1000
        return [mm for at, mm in FRONT_MM if at <= seconds][-1], VALID

    def fly(self, ms, power):
        pass
