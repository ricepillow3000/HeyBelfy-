"""Her brain: 40 numbers from her last 4 looks go in, a memory of 128 numbers, one of 5 moves comes out."""

import json
from pathlib import Path

import torch
from torch import nn

from bodies import CARD, LOOKS, TOLD

SIZE, MOVES, BODY = 128, 5, 25


class Net(nn.Module):
    def __init__(self, more=0):
        """more is how many extra body numbers the judge is told. The long seal has 2."""
        super().__init__()
        self.eye, self.cell, self.will = nn.Linear(LOOKS, SIZE), nn.LSTM(SIZE, SIZE), nn.Linear(2 * SIZE, MOVES)
        told = TOLD + BODY + more + 10 + SIZE
        self.worth = nn.Sequential(
            nn.Linear(told, SIZE), nn.Tanh(), nn.Linear(SIZE, SIZE), nn.Tanh(), nn.Linear(SIZE, 1)
        )

    @staticmethod
    def blank(n):
        return torch.zeros(1, n, SIZE, device=CARD), torch.zeros(1, n, SIZE, device=CARD)

    def remember(self, looks, memory):
        """A whole stretch of looks at once, time first. Gives what she sees, what she remembers and her new memory."""
        eye = torch.tanh(self.eye(looks.clamp(-5, 5)))
        kept, memory = self.cell(eye, memory)
        return torch.cat([eye, kept], 2), memory

    def think(self, looks, memory):
        """One look, for flying. A single cell is 20 times quicker here than a stretch of one."""
        eye, cell = torch.tanh(self.eye(looks.clamp(-5, 5))), self.cell
        kept, inside = torch.lstm_cell(eye, [part[0] for part in memory], *cell.all_weights[0])
        return self.will(torch.cat([eye, kept], 1)), (kept[None], inside[None])

    def load(self, path):
        layers = json.loads(Path(path).read_text())["layers"]
        mine = {name: p for name, p in self.named_parameters() if not name.startswith("worth")}
        with torch.no_grad():
            for name, p in mine.items():
                p.copy_(torch.tensor(layers[name.removesuffix("_l0")]))
        return self

    def save(self, path, note):
        layers = {
            name.removesuffix("_l0"): p.tolist() for name, p in self.named_parameters() if not name.startswith("worth")
        }
        if not all(p.isfinite().all() for p in self.parameters()):
            raise SystemExit(f"{path} would hold a number that isn't real, so I don't save it")
        Path(path).write_text(json.dumps({"layers": layers, "note": note}))
