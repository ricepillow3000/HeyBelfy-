"""How many moves a second she flies with random moves. python speed.py [seal]"""

import sys
import time

import torch

from bodies import CARD, Crew

MOVES = 200

if __name__ == "__main__":
    for n in (1024, 4096, 16384, 65536):
        crew, rates = Crew("practice", n, seed=0, shape=(sys.argv + ["round"])[1]), []
        for _ in range(4):
            crew.begin(torch.ones(n, dtype=torch.bool))
            torch.cuda.synchronize()
            began = time.perf_counter()
            for _ in range(MOVES):
                crew.fly((torch.rand(n, device=CARD) * 5).long())
            torch.cuda.synchronize()
            spent = time.perf_counter() - began
            flown = crew.now.steps.sum().item() / 12
            rates.append(flown / spent / 1e6)
        print(
            f"{n:6d} Belfys: {', '.join(f'{r:.2f}' for r in rates[1:])} million moves a second, {flown / n / MOVES:.1%} of the moves really flown, {torch.cuda.max_memory_reserved(CARD) / 1e9:.2f} GB"
        )
