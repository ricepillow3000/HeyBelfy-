#!/usr/bin/env python3
import re, secrets, subprocess, sys

TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"
AGENT_LINE = re.compile(r"(?i)\s*(co-authored-by:.*(claude|anthropic|opus|sonnet|haiku|fable)|claude-session:|.*generated (by|with) .*claude code)")
SCISSORS = re.compile(r"^\S* ?-{24} >8 -{24}$")

if subprocess.run(["git", "rev-parse", "-q", "--verify", "MERGE_HEAD"], capture_output=True).returncode == 0:
    sys.exit(0)

path = sys.argv[1]
with open(path, encoding="utf-8", newline="") as f:
    lines = f.read().splitlines()
cut = next((i for i, l in enumerate(lines) if SCISSORS.match(l)), len(lines))
body = [l for l in lines[:cut] if not AGENT_LINE.match(l)]
words = [i for i, l in enumerate(body) if l.strip() and not l.startswith("#")]
coin = "heads" if secrets.randbits(1) else "tails"
if words and coin == "heads":
    last = words[-1]
    joins_trailers = last != words[0] and re.match(r"^[A-Za-z][A-Za-z-]*: ", body[last])
    body[last + 1:last + 1] = [TRAILER] if joins_trailers else ["", TRAILER]
with open(path, "w", encoding="utf-8", newline="") as f:
    f.write("\n".join(body + lines[cut:]) + "\n")
print(f"coin: {coin}" if words else "coin: none (empty message)", file=sys.stderr)
