import argparse
import json
import os
import time

import crew
import flight
import numpy as np
import pilots
import torch
from torch import nn

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
COPIES, LENGTH, PASSES, PARTS, WARM_ROUNDS = 1024, 64, 4, 4, 8
GAMMA, SMOOTH, CLIP, CURIOUS, RATE = 0.995, 0.95, 0.2, 0.01, 2.5e-4
SIZE, MOVES = pilots.MEMORY, 5
DOORS_M, OLD_LESSON_SHARE = (0.71, 0.80, 0.90), 0.25


class Net(nn.Module):
    def __init__(self, layers, note):
        super().__init__()
        sees = flight.LOOKS + flight.NOTE * note
        self.eye, self.cell, self.will = nn.Linear(sees, SIZE), nn.LSTMCell(SIZE, SIZE), nn.Linear(2 * SIZE, MOVES)
        self.worth = nn.Sequential(nn.Linear(flight.TOLD + SIZE, SIZE), nn.Tanh(), nn.Linear(SIZE, SIZE), nn.Tanh(), nn.Linear(SIZE, 1))
        with torch.no_grad():
            for name, numbers in layers.items():
                old, new = torch.tensor(numbers, dtype=torch.float32), self.get_parameter(name)
                if name == "eye.weight":
                    old = torch.cat([old, old.new_zeros(SIZE, sees - old.shape[1])], 1)
                new.copy_(old)

    def think(self, seen, memory):
        eye = torch.tanh(self.eye(seen))
        memory = self.cell(eye, memory)
        return self.will(torch.cat([eye, memory[0]], 1)), memory

    def look_back(self, seen, told, memory, take, real, who, first, back):
        eye = torch.tanh(self.eye(seen))
        rows = eye.flatten(0, 1)[take] * real[:, :, None]
        begun = tuple((m[who] * first[:, None])[None].contiguous() for m in memory)
        weights = [self.cell.weight_ih, self.cell.weight_hh, self.cell.bias_ih, self.cell.bias_hh]
        out = torch._VF.lstm(rows, begun, weights, True, 1, 0.0, self.training, False, False)[0]
        kept = out.flatten(0, 1)[back].view(*seen.shape[:2], SIZE)
        return self.will(torch.cat([eye, kept], 2)), self.worth(torch.cat([told, kept.detach()], 2))[:, :, 0]


def one_row_a_trip(fresh):
    length, copies = fresh.shape
    cut = fresh.copy()
    cut[0] = True
    who, starts = np.nonzero(cut.T)
    ends = np.append(starts[1:], length)
    ends[np.append(who[1:] != who[:-1], True)] = length
    steps = np.arange((ends - starts).max())[:, None]
    real, rows = steps < ends - starts, starts + steps
    back = np.empty(length * copies, np.int64)
    back[(rows * copies + who)[real]] = np.flatnonzero(real)
    plan = np.minimum(rows, length - 1) * copies + who, real, who, (starts == 0) & ~fresh[0, who], back
    return [torch.from_numpy(x.astype(np.int64)).to(DEVICE) for x in plan]


def policy(will):
    return torch.distributions.Categorical(logits=will, validate_args=False)


def save(path, net, note):
    layers = {name: p.detach().cpu().double().numpy().tolist() for name, p in net.named_parameters() if not name.startswith("worth")}
    if not all(np.isfinite(numbers).all() for numbers in layers.values()):
        raise SystemExit("a number in this brain isn't real, so I don't save it")
    half = path.with_suffix(".tmp")
    half.write_text(json.dumps({"note": note, "layers": layers}) + "\n", encoding="utf-8", newline="\n")
    os.replace(half, path)


class Practice:
    def __init__(self, seed, net, town):
        self.net, self.town, self.dice = net, town, np.random.default_rng([seed, 1])
        self.flock, self.lesson = crew.Crew(town, COPIES, seed), np.zeros(COPIES, int)
        self.begin(np.arange(COPIES))
        self.flock.ticks[:] = self.dice.integers(0, self.flock.whole)
        self.memory, self.fresh = [torch.zeros(COPIES, SIZE, device=DEVICE) for _ in range(2)], np.ones(COPIES, bool)
        self.rooms, self.counted, self.trips, self.hits = np.zeros(COPIES), np.zeros(COPIES, bool), [], 0
        self.note = net.eye.in_features > flight.LOOKS

    def begin(self, who):
        last = len(crew.LESSONS) - 1
        self.lesson[who] = np.where(self.dice.random(len(who)) < OLD_LESSON_SHARE, self.dice.integers(0, last + 1, len(who)), last)
        for e in who:
            self.flock.begin([e], [self.dice.integers(len(self.town.size))], crew.LESSONS[self.lesson[e]])

    def look(self):
        felt = np.hstack([self.flock.looks, self.flock.door_note()]) if self.note else self.flock.looks
        stay = torch.from_numpy(~self.fresh[:, None]).to(DEVICE)
        return torch.from_numpy(felt).to(DEVICE).clamp(-5, 5), [m * stay for m in self.memory]

    def told(self):
        return torch.from_numpy(self.flock.told()).to(DEVICE).clamp(-5, 5)

    def move(self, moves):
        self.flock.step(moves)
        self.fresh, pay = self.flock.over.copy(), self.flock.pay.copy()
        self.rooms, self.hits = self.rooms + self.flock.news, self.hits + self.flock.hits.sum()
        done = np.flatnonzero(self.fresh)
        self.trips += self.rooms[done[(self.lesson[done] == len(crew.LESSONS) - 1) & self.counted[done]]].tolist()
        self.rooms[done], self.counted[done] = 0, True
        self.begin(done)
        return pay

    def fly(self):
        begun, fresh, paid, rows = [m.clone() for m in self.memory], [], [], []
        with torch.no_grad():
            for _ in range(LENGTH):
                fresh.append(self.fresh)
                seen, memory = self.look()
                will, self.memory = self.net.think(seen, memory)
                moves = policy(will).sample()
                rows.append((seen, self.told(), will, moves, self.memory[0]))
                paid.append(self.move(moves.cpu().numpy()))
            fresh.append(self.fresh)
            last = self.net.think(*self.look())[1][0]
            seen, told, will, moves, said = (torch.stack(x) for x in zip(*rows))
            pairs = [*zip(told, said), (self.told(), last)]
            worth = torch.stack([self.net.worth(torch.cat(pair, 1))[:, 0] for pair in pairs])
        return begun, np.array(fresh), np.array(paid, np.float32), seen, told, will, moves, worth


def advantages(paid, worth, fresh):
    gain, better, stay = np.zeros(COPIES, np.float32), np.empty_like(paid), 1 - fresh[1:].astype(np.float32)
    for t in reversed(range(LENGTH)):
        gain = paid[t] + np.float32(GAMMA) * worth[t + 1] * stay[t] - worth[t] + np.float32(GAMMA * SMOOTH) * stay[t] * gain
        better[t] = gain
    return better


def learn(net, adam, flown, warm):
    begun, fresh, paid, seen, told, will, moves, worth = flown
    before = policy(will).log_prob(moves)
    better = torch.from_numpy(advantages(paid, worth.cpu().numpy(), fresh)).to(DEVICE)
    aim = better + worth[:-1]
    for order in torch.stack([torch.randperm(COPIES, device=DEVICE) for _ in range(PASSES)]):
        for part in order.chunk(PARTS):
            plan = one_row_a_trip(fresh[:-1, part.cpu().numpy()])
            will, value = net.look_back(seen[:, part], told[:, part], [m[part] for m in begun], *plan)
            loss = 0.5 * (value - aim[:, part]).square().mean()
            if warm:
                now, gain = policy(will), better[:, part]
                ratio = (now.log_prob(moves[:, part]) - before[:, part]).exp()
                gain = (gain - gain.mean()) / (gain.std() + 1e-8)
                loss = loss - torch.min(gain * ratio, gain * ratio.clamp(1 - CLIP, 1 + CLIP)).mean() - CURIOUS * now.entropy().mean()
            adam.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 0.5)
            adam.step()


def practise(name, seed, moves, start, note, town):
    torch.manual_seed(seed)
    layers = pilots.brain_layers(start)
    net = Net(layers, note or len(layers["eye.weight"][0]) > flight.LOOKS).to(DEVICE)
    adam, practice = torch.optim.Adam(net.parameters(), RATE, eps=1e-5), Practice(seed, net, town)
    done, rounds, began, told_when = 0, 0, time.monotonic(), 0.0
    while done < moves:
        for group in adam.param_groups:
            group["lr"] = RATE * max(1 - done / moves, 0.1)
        learn(net, adam, practice.fly(), rounds >= WARM_ROUNDS)
        done, rounds, spent = done + COPIES * LENGTH, rounds + 1, time.monotonic() - began
        if spent - told_when > 60 or done >= moves:
            told_when, last = spent, practice.trips[-3000:]
            print(f"min {spent / 60:.1f}, moves {done / 1e6:.1f} million, rooms a practice trip {np.mean(last or [0]):.3f} of {len(last)}, hard hits {practice.hits}", flush=True)
    path = pilots.BRAINS / f"{name}_{seed}.json"
    save(path, net, {"seed": seed, "practised": done, "start": start, "minutes": spent / 60})
    print(f"saved {path.name}, now run score.py {path.stem}", flush=True)


def main():
    ask = argparse.ArgumentParser(description="Practises a brain in still air and saves it in brains.")
    ask.add_argument("name")
    ask.add_argument("--seed", type=int, default=1)
    ask.add_argument("--moves", type=float, default=12, help="in millions")
    ask.add_argument("--start", default="calm_1", help="the brain in brains that goes on practising")
    ask.add_argument("--note", action="store_true", help="she also gets the simulator's perfect door note")
    said = ask.parse_args()
    if (pilots.BRAINS / f"{said.name}_{said.seed}.json").exists():
        ask.error(f"{said.name}_{said.seed} is already in brains. Pick another name or --seed, so no brain is lost")
    if said.moves * 1e6 <= WARM_ROUNDS * COPIES * LENGTH:
        ask.error("she only starts to learn after 0.52 million moves, so ask for more")
    print(f"practising on the {DEVICE}, building {3 * len(crew.PRACTICE_HOMES)} homes first", flush=True)
    practise(said.name, said.seed, said.moves * 1e6, said.start, said.note, crew.build_town(crew.PRACTICE_HOMES, DOORS_M))


if __name__ == "__main__":
    main()
