#!/usr/bin/env python3
import re, secrets, sys
p = sys.argv[1]
msg = open(p, encoding="utf-8").read()
lines = [l for l in msg.splitlines() if not re.match(r"(?i)\s*(co-authored-by:|claude-session:|.*generated (by|with) .*claude code)", l)]
msg = "\n".join(lines).rstrip() + "\n"
coin = "heads" if secrets.randbits(1) else "tails"
if coin == "heads":
    msg += "\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
open(p, "w", encoding="utf-8").write(msg)
print(f"coin: {coin}", file=sys.stderr)
