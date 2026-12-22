"""Belfy's flying loop on the robot: look, pick a move, send it, write the step down.
sense() gives (look, felt): one look from her sensors (the same numbers the sim gives) and what she felt then (reward.Felt).
It should wait for the next 0.1 s tick, because the brain learned with looks 0.1 s apart (DT in sim/python/belfy_env.py).
send(move) flies the move (0..4, see brain.MOVES). When the flight ends for any reason, she gets one last send(0), idle.
reward(before, move, after) scores each real step from what she felt before and after it, as (reward, level, reason).
Pass reward.score to use the same 5-level table as the sim. Leave it out and the log shows - for all three.
Each log line is: step, move, reward, level, reason, then the look the move came from, split by tabs. A new flight adds to the log and never wipes it.
"""
import itertools


def run(brain, sense, send, log, steps=None, reward=None):
    brain.reset()
    try:
        with open(log, "a", encoding="utf-8") as out:
            look, felt = sense()
            for step in itertools.count() if steps is None else range(steps):
                move = brain.pick(brain.observe(look))
                send(move)
                next_look, next_felt = sense()
                scored = ("-", "-", "-") if reward is None else reward(felt, move, next_felt)
                out.write("\t".join(map(str, (step, move, *scored, " ".join(f"{v:.9g}" for v in look)))) + "\n")
                out.flush()
                look, felt = next_look, next_felt
    finally:
        send(0)
