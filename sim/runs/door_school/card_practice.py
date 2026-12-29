"""Practising with fewer stops, for a flock on the graphics card. The card is quick, but handing it 30,000 tiny jobs a round isn't.

test_card_practice.py says if it still learns the same as school.py. card_timing/make_switch.py puts it in a copy of school.py."""
from typing import NamedTuple

import torch

torch.backends.cudnn.allow_tf32 = False


def look_back(net, seen, told, memory, fresh):
    """school.py's look_back with her whole memory in one job. A trip that begins in the middle of the piece gets a row of its own, so her memory starts empty there.
    torch.lstm is what torch.nn.LSTM runs. Its weights have the same shapes and order as torch.nn.LSTMCell's.
    allow_tf32 rounds numbers to save time, and put her memory 0.0001 off, so it's turned off."""
    eye, (long, n) = torch.tanh(net.eye(seen)), fresh.shape
    begins = fresh > 0
    begins[0] = True
    row = begins.T.flatten().cumsum(0).view(n, long).T - 1
    when = torch.arange(long, device=fresh.device)[:, None]
    spot = when - torch.where(begins, when, 0).cummax(0).values
    rows, size = int(row[-1, -1]) + 1, eye.shape[2]
    first = [eye.new_zeros(1, rows, size).index_put((torch.zeros_like(row[0]), row[0]), m * (1 - fresh[0])[:, None]) for m in memory]
    cell = net.cell
    kept = torch.lstm(eye.new_zeros(long, rows, size).index_put((spot, row), eye), first, [cell.weight_ih, cell.weight_hh, cell.bias_ih, cell.bias_hh], True, 1, 0.0, True, False, False)[0][spot, row]
    return net.will(torch.cat([eye, kept], 2)), net.worth(torch.cat([told, kept.detach()], 2))[:, :, 0], kept


def pick(will):
    """A move for everybody, by the chances in will. torch's own pick rolls the same dice, but stops to ask the card a question first."""
    chance = will.softmax(1)
    return (chance / torch.empty_like(chance).exponential_()).argmax(1)


class Piece(NamedTuple):
    """What she learns from: her memory at the start, then a row for each move. ended is 1 for a trip of the newest lesson that reached a new room, 0 for one that didn't, and nan where none ended."""
    start: list
    seen: torch.Tensor
    told: torch.Tensor
    begun: torch.Tensor
    moves: torch.Tensor
    said: torch.Tensor
    better: torch.Tensor
    aim: torch.Tensor
    ended: torch.Tensor


class Flight:
    """One piece of practice for the whole flock, like the loop in school.py: look, pick, fly, start again, then add up the pay.
    The first call records every job for the card. Each call then plays the recording once, with new dice, and gives the same tensors with new numbers in them.
    A recording can't ask the card anything, so nothing in piece() may wait for an answer or change its shape. One look before it warms up torch's tools, because they can't be opened while recording. It can't copy the wall pilot, that one thinks on the PC."""

    def __init__(self, crew, net, how, lessons, homes, senses):
        self.crew, self.net, self.how, self.homes, self.senses, self.graph = crew, net, how, homes, senses, None
        self.lessons = torch.tensor(lessons, dtype=torch.float64, device="cuda")
        self.stage, self.which = torch.zeros((), dtype=torch.int64, device="cuda"), torch.zeros(crew.n, dtype=torch.int64, device="cuda")
        self.got, self.counted, self.fresh = torch.zeros(crew.n, device="cuda"), torch.zeros(crew.n, dtype=torch.bool, device="cuda"), torch.ones(crew.n, device="cuda")
        self.memory = [torch.zeros(crew.n, net.cell.hidden_size, device="cuda") for _ in range(2)]
        self.begin(torch.ones(crew.n, dtype=torch.bool, device="cuda"))
        crew.check()
        crew.ticks[:] = (torch.rand(crew.n, device="cuda") * crew.whole).long()

    def begin(self, who):
        n = self.crew.n
        old = (torch.rand(n, device="cuda") * (self.stage + 1)).long()
        self.which.copy_(torch.where(who, torch.where(torch.rand(n, device="cuda") < 0.25, old, self.stage), self.which))
        self.crew.begin(who, torch.randint(self.homes, (n,), device="cuda"), *self.lessons[self.which].T, ask=False)

    def next_lesson(self):
        self.stage += 1
        self.counted[:] = False

    def think(self, memory, fresh):
        told = self.crew.told()
        seen, told = (told if self.senses == "told" else self.crew.looks.clone()).clamp(-5, 5), told.clamp(-5, 5)
        return seen, told, *self.net(seen, told, [m * (1 - fresh)[:, None] for m in memory])

    def piece(self):
        crew, how, memory, fresh, rows = self.crew, self.how, self.memory, self.fresh, []
        start = [m.clone() for m in memory]
        for _ in range(how["decisions"]):
            seen, told, will, worth, memory = self.think(memory, fresh)
            move = pick(will)
            crew.step(move)
            self.got += crew.news
            over = crew.over.clone()
            ended = torch.where(over & (self.which == self.stage) & self.counted, self.got > 0, torch.nan)
            rows.append((seen, told, fresh, move, will.log_softmax(1).gather(1, move[:, None])[:, 0], worth, crew.pay.float(), over.float(), ended))
            self.got.masked_fill_(over, 0)
            self.counted |= over
            fresh = rows[-1][7]
            self.begin(over)
        after = self.think(memory, fresh)[3]
        seen, told, begun, moves, said, worth, pay, over, ended = map(torch.stack, zip(*rows))
        gain, better = torch.zeros_like(after), torch.zeros_like(pay)
        for t in reversed(range(len(rows))):
            gain = pay[t] + how["gamma"] * after * (1 - over[t]) - worth[t] + how["gamma"] * how["smooth"] * (1 - over[t]) * gain
            better[t], after = gain, worth[t]
        for kept, new in zip((*self.memory, self.fresh), (*memory, fresh)):
            kept.copy_(new)
        return Piece(start, seen, told, begun, moves, said, better, better + worth, ended)

    @torch.no_grad()
    def __call__(self):
        if self.graph is None:
            self.think(self.memory, self.fresh)
            self.graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(self.graph):
                self.rows = self.piece()
        self.graph.replay()
        self.crew.check()
        return self.rows
