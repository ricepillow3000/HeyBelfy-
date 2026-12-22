"""Reads a chirp back out of a WAV with an FFT and checks each tone against belfy_pico.ino's chirp.

    python chirp_fft.py proof/chirp.wav

Every 1 ms it takes an FFT of the 20 ms around that moment. A tone is a run of loud moments whose strongest pitch stays
within 3%. Its pitch is the peak of one FFT over the whole run, and its length is how long the run lasts. The limits are
PREREG.md's twin check: each tone within 1% of the .ino's pitch, lasting from 3 ms under to 20 ms over the .ino's length.
"""

import argparse
import itertools
import pathlib
import sys
import wave

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

from pretend_pico import CHIRP

PITCH, UNDER_MS, OVER_MS = 0.01, 3, 20
STEP_MS, LOOK_MS, SAME = 1, 20, 0.03


def peak(samples, rate, n):
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples)), n)) + 1e-12
    k = int(np.argmax(spectrum[1:-1])) + 1
    a, b, c = np.log(spectrum[k - 1:k + 2])
    return (k + 0.5 * (a - c) / (a - 2 * b + c)) * rate / n


def measure(path):
    with wave.open(str(path)) as w:
        rate = w.getframerate()
        sound = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
    step, look = rate * STEP_MS // 1000, rate * LOOK_MS // 1000
    padded = np.pad(sound, look // 2)
    moments = range(0, len(sound), step)
    loudness = [float(np.sum(padded[i:i + look] ** 2)) for i in moments]
    runs = []
    for i, loud in zip(moments, loudness):
        pitch = peak(padded[i:i + look], rate, 1 << 14) if loud > max(loudness) / 2 else None
        if pitch and runs and runs[-1][-1][1] and abs(pitch - runs[-1][-1][1]) <= SAME * runs[-1][-1][1]:
            runs[-1].append((i, pitch))
        else:
            runs.append([(i, pitch)])
    tones = [run for run in runs if run[0][1]]
    return [(peak(sound[run[0][0]:run[-1][0] + step], rate, 1 << 18), len(run) * step / rate * 1000) for run in tones]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read a chirp back out of a WAV and check it against belfy_pico.ino")
    parser.add_argument("wav", help="a WAV from pretend_pico.py --wav")
    args = parser.parse_args(argv)
    good = True
    for n, (want, got) in enumerate(itertools.zip_longest(CHIRP, measure(args.wav)), 1):
        ok = bool(want and got and abs(got[0] - want[0]) <= PITCH * want[0] and want[1] - UNDER_MS <= got[1] <= want[1] + OVER_MS)
        good &= ok
        heard = f"{got[0]:7.1f} Hz for {got[1]:5.1f} ms" if got else "nothing"
        wanted = f"{want[0]} Hz for {want[1]} ms" if want else "no tone"
        print(f"tone {n}: {heard}   belfy_pico.ino: {wanted}   {'ok' if ok else 'NOT ok'}")
    if not good:
        raise SystemExit("This chirp doesn't match belfy_pico.ino's.")


if __name__ == "__main__":
    main()
