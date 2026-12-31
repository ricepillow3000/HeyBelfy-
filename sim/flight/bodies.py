"""Many Belfys on the graphics card. fly.cu is one Belfy's flight in plain C++, and every Belfy gets her own thread."""

import ctypes
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
CARD = "cuda"
IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)
LOOKS, TOLD, BOXES = 40, 25, 30
FILE = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
NUMBERS = {name: row["value"] for name, row in FILE.items() if name != "about"}
PAINTS = ("paint", "things")
FLIGHT = (HERE / "fly.cu").read_text(encoding="utf-8")
PRINT = hashlib.sha256("".join(FLIGHT.split()).encode()).hexdigest()[:12]
if NUMBERS.pop("flight") != PRINT:
    raise SystemExit(f"fly.cu changed. Put {PRINT} beside flight in body.json, and give the score book a new world")
DRAWN = [name for name, value in NUMBERS.items() if isinstance(value, list) and name not in PAINTS] + ["missed"]
NOW = ["x", "y", "vx", "vy", "heading", "spin", "left", "right", "escape", "side", "toss", "steps", "on", "heard", "quiet", "close", "front", "been", "last_step", "home", "flown", "rested"]
OUT = ["pay", "news", "hits", "touches", "over"]
EVEN_ON_A_LOG = ("light", "around")
LESSONS = ((0.5, 120), (1.0, 180), (2.0, 300), (math.pi, 450), (math.pi, 600))


def told_body(words):
    """share=0.35 fixes a number, air=0,0.1 draws it again for each trip."""
    pairs = (word.split("=") for word in words)
    return {name: [*map(float, value.split(","))] if "," in value else float(value) for name, value in pairs}


class Table:
    """One row for each Belfy and a name for each column. fly.cu sees the same rows as structs."""

    def __init__(self, names, n):
        self.rows = torch.zeros(n, len(names), device=CARD)
        for column, name in enumerate(names):
            setattr(self, name, self.rows[:, column])


def check(failed, log=""):
    if failed:
        raise RuntimeError(f"the card said no, code {failed} {log}")


class Program:
    """Compiles fly.cu with the compiler that comes inside torch and runs it on torch's own tensors."""

    def __init__(self, fixed):
        torch.cuda.init()
        compiler = ctypes.CDLL(next((Path(torch.__file__).parent / "lib").glob("nvrtc64_*.dll")))
        self.driver = ctypes.WinDLL("nvcuda.dll")
        tables = {"Body": DRAWN, "Now": NOW, "Out": OUT}
        structs = [f"struct {name} {{ float {', '.join(columns)}; }};" for name, columns in tables.items()]
        source = "\n".join([*structs, FLIGHT]).encode()
        options = [f"-D{name.upper()}={float(value)!r}f" for name, value in fixed.items()]
        chip = "sm_{}{}".format(*torch.cuda.get_device_capability())
        options += [f"-DTOLD={TOLD}", f"--gpu-architecture={chip}", "--use_fast_math"]
        listed = (ctypes.c_char_p * len(options))(*map(str.encode, options))
        program, size = ctypes.c_void_p(), ctypes.c_size_t()
        check(compiler.nvrtcCreateProgram(ctypes.byref(program), source, b"fly.cu", 0, None, None))
        failed = compiler.nvrtcCompileProgram(program, len(options), listed)
        compiler.nvrtcGetProgramLogSize(program, ctypes.byref(size))
        log = ctypes.create_string_buffer(size.value)
        compiler.nvrtcGetProgramLog(program, log)
        check(failed, log.value.decode())
        compiler.nvrtcGetCUBINSize(program, ctypes.byref(size))
        code = ctypes.create_string_buffer(size.value)
        compiler.nvrtcGetCUBIN(program, code)
        module, self.kernel = ctypes.c_void_p(), ctypes.c_void_p()
        torch.zeros(1, device=CARD)
        check(self.driver.cuModuleLoadData(ctypes.byref(module), code))
        check(self.driver.cuModuleGetFunction(ctypes.byref(self.kernel), module, b"fly"))

    def __call__(self, *given):
        values = [ctypes.c_void_p(x.data_ptr()) if torch.is_tensor(x) else ctypes.c_int(x) for x in given]
        places = (ctypes.c_void_p * len(values))(*map(ctypes.addressof, values))
        stream = ctypes.c_void_p(torch.cuda.current_stream().cuda_stream)
        check(self.driver.cuLaunchKernel(self.kernel, -(-given[0] // 64), 1, 1, 64, 1, 1, 0, stream, places, None))


class Crew:
    """n Belfys, each in a home of her own. Name any number from body.json to fix it, like air=0.0 or rub=0.3."""

    def __init__(self, homes, n, seed, looks_a_move=4, **fixed):
        if wrong := set(fixed) - set(NUMBERS):
            raise ValueError(f"body.json has no {sorted(wrong)}")
        numbers, self.fixed, self.n, self.looks_a_move = NUMBERS | fixed, fixed, n, looks_a_move
        self.saved = np.load(HERE / f"homes_{homes}.npz")
        self.home, self.first, self.way = (torch.from_numpy(self.saved[k]).to(CARD) for k in ("home", "first", "way"))
        self.starts = torch.from_numpy(self.saved["starts"]).to(CARD) if "starts" in self.saved else None
        ends = [numbers[name] for name in (*DRAWN, *PAINTS)]
        ends = [end if isinstance(end, list) else [end, end] for end in ends]
        self.low, self.high = torch.tensor(ends, device=CARD).T
        self.logs = [k for k, name in enumerate(DRAWN) if name in EVEN_ON_A_LOG]
        self.program = Program({name: value for name, value in numbers.items() if name not in (*DRAWN, *PAINTS)})
        self.now, self.body, self.out = Table(NOW, n), Table(DRAWN, n), Table(OUT, n)
        self.looks, self.told = torch.zeros(n, LOOKS, device=CARD), torch.zeros(n, TOLD, device=CARD)
        self.shine, self.moves = torch.zeros(n, 4 + BOXES, device=CARD), torch.zeros(n, dtype=torch.long, device=CARD)
        torch.manual_seed(seed)
        self.turn = torch.randint(2**31, (1,), device=CARD)
        homes = (self.turn, self.home, self.first, self.way)
        belfys = (self.body.rows, self.shine, self.moves, self.now.rows, self.looks, self.told, self.out.rows)
        self.shared = homes + belfys

    def run(self, starting):
        self.turn += 1
        self.program(self.n, self.looks_a_move, starting, *self.shared)

    def fly(self, moves):
        self.moves.copy_(moves)
        self.run(0)

    def begin(self, who, lesson=None):
        """New trips for who, a yes or no for each Belfy: a new home, spot, body, light and paint."""
        n, who = self.n, who.to(CARD)[:, None]
        lesson = torch.full((n,), len(LESSONS) - 1, device=CARD) if lesson is None else lesson
        home = torch.randint(self.starts.shape[0], (n,), device=CARD)
        spot = torch.randint(self.starts.shape[2], (n,), device=CARD)
        x, y, aim, room = self.starts[home, lesson, spot].T
        facing, seconds = torch.tensor(LESSONS, device=CARD)[lesson].T
        body = self.low + (self.high - self.low) * torch.rand(n, len(self.low), device=CARD)
        low, high = self.low[self.logs], self.high[self.logs]
        body[:, self.logs] = low * (high / low) ** torch.rand(n, len(self.logs), device=CARD)
        things = self.low[-1] + (self.high[-1] - self.low[-1]) * torch.rand(n, 4 + BOXES, device=CARD)
        painted = torch.arange(4 + BOXES, device=CARD) < 4 + self.home[home, 5:6]
        now = Table(NOW, n)
        now.x[:], now.y[:], now.home[:] = x, y, home
        now.heading[:] = aim + facing * (2 * torch.rand(n, device=CARD) - 1)
        now.been[:], now.last_step[:], now.steps[:] = 2**room, seconds * 10, -1
        self.settle(who, now.rows, body[:, :-2], torch.where(painted, body[:, -2:-1], things))

    def sit_exam(self):
        """The trips saved with the homes, so every brain meets the same homes, spots and bodies."""
        names = (*DRAWN[:-1], "start", "shine")
        saved = {name: torch.from_numpy(self.saved["exam_" + name][: self.n]).to(CARD) for name in names}
        now, body = Table(NOW, self.n), Table(DRAWN, self.n)
        now.x[:], now.y[:], now.heading[:], room = saved["start"].T
        now.home[:], now.been[:] = torch.arange(self.n, device=CARD), 2**room
        now.last_step[:], now.steps[:] = LESSONS[-1][1] * 10, -1
        for name in DRAWN:
            getattr(body, name)[:] = self.fixed.get(name, saved.get(name, NUMBERS["missed"]))
        self.settle(torch.ones(self.n, 1, dtype=torch.bool, device=CARD), now.rows, body.rows, saved["shine"])

    def settle(self, who, now, body, shine):
        for mine, new in ((self.now.rows, now), (self.body.rows, body), (self.shine, shine)):
            mine.copy_(torch.where(who, new, mine))
        self.run(1)
