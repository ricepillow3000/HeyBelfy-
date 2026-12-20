"""Belfy's flying loop on the robot: look, pick a move, send it, write the step down.
read_look() gives one look from her sensors (the same numbers the sim gives). It should wait for the next 0.1 s tick, because the brain learned with looks 0.1 s apart (DT in sim/python/belfy_env.py).
send(move) flies the move (0..4, see brain.MOVES). When the flight ends for any reason, she gets one last send(0), idle.
reward(before, move, after) is where the reward table scores each real step. Until that ticket lands, leave it out and the log shows -.
Each log line is: step, move, reward, then the look the move came from, split by tabs. A new flight adds to the log and never wipes it.
"""
import itertools


def run(brain, read_look, send, log, steps=None, reward=None):
    brain.reset()
    try:
        with open(log, "a", encoding="utf-8") as out:
            before = read_look()
            for step in itertools.count() if steps is None else range(steps):
                move = brain.pick(brain.observe(before))
                send(move)
                after = read_look()
                score = "-" if reward is None else reward(before, move, after)
                out.write(f"{step}\t{move}\t{score}\t{' '.join(f'{v:.9g}' for v in before)}\n")
                out.flush()
                before = after
    finally:
        send(0)
