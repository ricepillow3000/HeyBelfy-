"""Practice from a saved brain, all of it on the graphics card.

python practise.py NAME SEED [--moves 12] [--crew 4096] [--start nose_3] [--marks 0 1 3] [--body air=0.0 share=0.35]"""

import argparse
import time

import torch
from torch import nn

from bodies import CARD, DRAWN, HERE, LESSONS, TOLD, Crew, told_body
from brain import SIZE, Net

LENGTH, GAMMA, SMOOTH, PASSES, TOGETHER = 64, 0.995, 0.95, 4, 256
RATE, CLIP, CURIOUS, JUDGE_FIRST = 2.5e-4, 0.2, 0.01, 524_288
FIRST_LOOK, OLD_LESSONS = 10, 0.25


def record(call):
    """The card remembers a list of jobs, so the processor can start them all with one word."""
    graph = torch.cuda.CUDAGraph()
    with torch.cuda.graph(graph):
        back = call()
    return graph, back


class Practice:
    """One round is LENGTH moves for everybody. A trip that ends waits for the next round to start again."""

    def __init__(self, net, crew, calm=0, guess=0):
        self.net, self.crew, self.calm, self.guess, n = net, crew, calm, guess, crew.n
        self.parts = list(net.parameters())
        if guess:
            self.says = nn.Linear(2 * SIZE, TOLD).to(CARD)
            self.parts += self.says.parameters()
        rate = torch.tensor(RATE, device=CARD)
        self.adam = torch.optim.Adam(self.parts, rate, eps=1e-5, fused=True, capturable=True)
        self.rounds, self.flight, self.update = 0, None, None
        self.order = torch.zeros(PASSES, n, dtype=torch.long, device=CARD)
        self.lesson, self.memory = torch.zeros(n, dtype=torch.long, device=CARD), Net.blank(n)
        self.trip_rooms, self.whole = torch.zeros(n, device=CARD), torch.zeros(n, device=CARD)
        self.tally = torch.zeros(4, device=CARD)
        low, high = crew.low[: len(DRAWN) - 1], crew.high[: len(DRAWN) - 1]
        self.low, self.span = low, (high - low).clamp(min=1e-6)
        self.start_trips(torch.ones(n, dtype=torch.bool, device=CARD))
        crew.now.steps += (torch.rand(n, device=CARD) * crew.now.last_step).floor()

    def start_trips(self, over):
        hardest = len(LESSONS) - 1
        easier = torch.rand(self.crew.n, device=CARD) < OLD_LESSONS
        drawn = torch.where(easier, (torch.rand(self.crew.n, device=CARD) * len(LESSONS)).long(), hardest)
        self.lesson.copy_(torch.where(over, drawn, self.lesson))
        for part in self.memory:
            part *= ~over[:, None]
        self.crew.begin(over, self.lesson)
        if self.calm:
            moving = ~(over & (torch.rand(self.crew.n, device=CARD) < self.calm))
            self.crew.body.air *= moving
            self.crew.told[:, 6:8] *= moving[:, None]

    def known(self):
        """What only the judge of her moves is told: the way to go, the walls, the wind and her own body."""
        crew, body = self.crew, (self.crew.body.rows[:, :-1] - self.low) / self.span
        return torch.cat([crew.told, crew.looks[:, -FIRST_LOOK:], body], 1).clamp(-5, 5)

    @torch.no_grad()
    def fly(self):
        self.rounds += 1
        if self.rounds == 1:
            flown = self.fly_round()
        else:
            self.flight = self.flight or record(self.fly_round)
            self.flight[0].replay()
            flown = self.flight[1]
        self.start_trips(self.crew.out.over > 0)
        return flown

    def fly_round(self):
        crew, memory, kept = self.crew, self.memory, []
        begun = tuple(part.clone() for part in memory)
        for _ in range(LENGTH):
            looks, known, alive = crew.looks.clone(), self.known(), 1 - crew.out.over
            will, memory = self.net.think(looks, memory)
            moves = (will - (-torch.rand_like(will).clamp(1e-10).log()).log()).argmax(1)
            crew.fly(moves)
            kept.append((looks, known, moves, crew.out.pay.clone(), alive, crew.out.over.clone()))
            self.count(alive)
        looks, known, moves, pay, alive, over = map(torch.stack, zip(*kept, strict=True))
        looks, known = torch.cat([looks, crew.looks[None]]), torch.cat([known, self.known()[None]])
        both, _ = self.net.remember(looks, begun)
        worth = self.net.worth(torch.cat([known, both[..., SIZE:]], 2))[..., 0]
        said = self.net.will(both[:-1]).log_softmax(2).gather(2, moves[..., None])[..., 0]
        better, gain = torch.empty_like(pay), 0
        for t in reversed(range(LENGTH)):
            gain = pay[t] + GAMMA * (1 - over[t]) * (worth[t + 1] + SMOOTH * gain) - worth[t]
            better[t] = gain
        flown = {"looks": looks[:-1], "known": known[:-1], "moves": moves, "alive": alive, "said": said}
        flown |= {"better": better, "aim": better + worth[:-1]}
        for mine, new in zip(self.memory, memory, strict=True):
            mine.copy_(new)
        return flown, begun

    def count(self, alive):
        """Moves, hard hits, whole trips and their rooms, added up on the card."""
        out = self.crew.out
        self.trip_rooms += out.news
        ended = alive * out.over
        whole = ended * self.whole * (self.lesson == len(LESSONS) - 1)
        self.tally += torch.stack([alive.sum(), out.hits.sum(), whole.sum(), (whole * self.trip_rooms).sum()])
        self.trip_rooms *= 1 - ended
        self.whole.copy_(torch.maximum(self.whole, ended))

    def learn(self, flown, begun, judge_only):
        for order in self.order:
            order.copy_(torch.randperm(self.crew.n, device=CARD))
        ready = self.flight and len(self.adam.state) == len(self.parts)
        if judge_only or not ready:
            self.learn_round(flown, begun, judge_only)
            return
        handed = (*flown.values(), *begun)
        self.update = self.update or (record(lambda: self.learn_round(flown, begun, False))[0], TOGETHER, handed)
        update, together, first = self.update
        if together != TOGETHER or [*map(id, handed)] != [*map(id, first)]:
            raise ValueError("learning was recorded for other flights or another group size, so start a new Practice")
        update.replay()

    def learn_round(self, flown, begun, judge_only):
        for order in self.order:
            for part in order.split(TOGETHER):
                self.learn_once(flown, begun, part, judge_only)

    def learn_once(self, flown, begun, part, judge_only):
        some = {name: value[:, part] for name, value in flown.items()}
        share = some["alive"] / some["alive"].sum()
        both, _ = self.net.remember(some["looks"], tuple(memory[:, part].contiguous() for memory in begun))
        worth = self.net.worth(torch.cat([some["known"], both[..., SIZE:].detach()], 2))[..., 0]
        loss = 0.5 * (share * (worth - some["aim"]).square()).sum()
        if self.guess:
            missed = (self.says(both.detach() if judge_only else both) - some["known"][..., :TOLD]).square().mean(2)
            loss = loss + self.guess * (share * missed).sum()
        if not judge_only:
            will = self.net.will(both).log_softmax(2)
            better = some["better"] - (share * some["better"]).sum()
            better = better / ((share * better.square()).sum().sqrt() + 1e-8)
            ratio = (will.gather(2, some["moves"][..., None])[..., 0] - some["said"]).exp()
            careful = torch.minimum(better * ratio, better * ratio.clamp(1 - CLIP, 1 + CLIP))
            loss = loss - (share * careful).sum()
            loss = loss + CURIOUS * (share * (will.exp() * will).sum(2)).sum()
        self.adam.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.parts, 0.5)
        self.adam.step()


def practise(name, seed, moves, crew=4096, start="nose_3", marks=(), calm=0, guess=0, **fixed):
    kept = HERE / f"p_{name}_{seed}.json"
    if kept.exists():
        raise SystemExit(f"{kept.name} is already a finished brain. Pick a new name or seed.")
    torch.manual_seed(seed)
    net, marks = Net().to(CARD), sorted(marks)
    if start != "blank":
        net.load(HERE / f"p_{start}.json")
    work, done, began = Practice(net, Crew("practice", crew, seed, **fixed), calm, guess), 0, time.perf_counter()
    while done < moves:
        while marks and done >= marks[0] * 1e6:
            spent = time.perf_counter() - began
            net.save(HERE / f"p_{name}_{seed}_at{marks.pop(0):g}.json", {"moves": done, "seconds": spent, "start": start})
        for group in work.adam.param_groups:
            group["lr"].fill_(RATE * max(1 - done / moves, 0.1))
        work.learn(*work.fly(), judge_only=done < JUDGE_FIRST)
        flown, hits, trips, rooms = work.tally.tolist()
        work.tally.zero_()
        done, spent = done + flown, time.perf_counter() - began
        practised = (
            f"{rooms / max(trips, 1):.3f} rooms a trip in {trips:.0f}, {hits / flown * 1e6:.0f} hard hits a million"
        )
        print(f"{spent:6.1f} s {done / 1e6:6.2f} million moves, {practised}", flush=True)
    note = {"name": name, "seed": seed, "moves": done, "seconds": spent, "crew": crew, "start": start, "fixed": fixed}
    note |= {"calm": calm, "guess": guess}
    net.save(kept, note)
    print(f"{done / spent:,.0f} moves a second, {torch.cuda.max_memory_allocated() / 1e9:.2f} GB at most")


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("name")
    ask.add_argument("seed", type=int)
    ask.add_argument("--moves", type=float, default=12, help="in millions")
    ask.add_argument("--crew", type=int, default=4096)
    ask.add_argument("--start", default="nose_3", help="a saved brain, or blank for one that knows nothing")
    ask.add_argument("--marks", type=float, nargs="*", default=[], help="also keep the brain at these millions of moves")
    ask.add_argument("--body", nargs="*", default=[], help="name=value from body.json, or name=low,high")
    ask.add_argument("--calm", type=float, default=0.0, help="share of trips with no moving air at all")
    ask.add_argument("--guess", type=float, default=0.0, help="how much guessing the judge's notes counts")
    said = ask.parse_args()
    extra = {"calm": said.calm, "guess": said.guess}
    practise(said.name, said.seed, said.moves * 1e6, said.crew, said.start, said.marks, **extra, **told_body(said.body))
