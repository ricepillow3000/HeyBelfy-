"""Makes the sound file of Belfy's chirp for the film, from the numbers in belfy_pico.ino. It's a made sound, not a recording of her.

    python chirp_wav.py OUT.wav
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runs" / "real_body"))

from pretend_pico import CHIRP, write_wav


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make Belfy's chirp as a WAV")
    parser.add_argument("wav")
    path = parser.parse_args(argv).wav
    write_wav(path, CHIRP)
    print(f"{path}: " + ", ".join(f"{hz} Hz for {ms} ms" for hz, ms in CHIRP) + " (made from belfy_pico.ino, not recorded)")


if __name__ == "__main__":
    main()
