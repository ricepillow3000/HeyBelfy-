"""Belfy's lessons, in order. Each one has a pass gate that the exam (gate.py) checks."""
from dataclasses import dataclass, field

import numpy as np

from homes import boxes, make_home, train_seed


@dataclass(frozen=True)
class Lesson:
    name: str
    n_boxes: int
    train_steps: int
    min_success: float
    max_hits: float
    max_steps: float
    passed: bool = True
    stack: int = 1
    ent_coef: float = 0.0
    env_kwargs: dict = field(default_factory=dict)
    start_from: str = ""
    home_level: int = 0


LESSONS = [
    Lesson("find_bed", n_boxes=0, train_steps=300_000, min_success=95.0, max_hits=0.2, max_steps=80.0, env_kwargs={"senses": "v2"}, passed=False),
    Lesson("dodge_boxes", n_boxes=3, train_steps=300_000, min_success=90.0, max_hits=1.0, max_steps=100.0, env_kwargs={"senses": "v2"}, passed=False),
    Lesson("gentle_flying", n_boxes=3, train_steps=6_000_000, min_success=98.0, max_hits=0.20, max_steps=120.0, passed=False,
           stack=4, ent_coef=0.01, env_kwargs={"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0}),
    Lesson("many_rooms", n_boxes=3, train_steps=6_000_000, min_success=98.0, max_hits=0.20, max_steps=120.0, passed=False,
           stack=4, ent_coef=0.01, env_kwargs={"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0, "room_sizes": True}, start_from="gentle_flying"),
]
MANY = LESSONS[-1]
LESSONS += [
    Lesson(f"bedroom_{i}", n_boxes=0, train_steps=MANY.train_steps, min_success=MANY.min_success, max_hits=MANY.max_hits, max_steps=MANY.max_steps,
           passed=False, stack=MANY.stack, ent_coef=MANY.ent_coef, start_from=LESSONS[-1].name if i == 1 else f"bedroom_{i - 1}", home_level=i,
           env_kwargs={k: v for k, v in MANY.env_kwargs.items() if k != "room_sizes"})
    for i in range(1, 6)
]


def home(seed, level):
    """One home as the env reads it: make_home plus its boxes."""
    h = make_home(seed, level)
    return {**h, "boxes": boxes(h).tolist()}


def pool(level, seed, size=1000, rehearse=0.2):
    """Training homes at this level, about a fifth from earlier levels so she keeps what she learned."""
    rng = np.random.default_rng(seed)
    return [home(train_seed(rng), int(rng.integers(level)) if rng.random() < rehearse else level) for _ in range(size)]


def refusal(lesson, lessons, models, seeds):
    """Why this lesson can't train yet (the lesson before it isn't passed, or its starting brain is missing), else an empty string."""
    i = lessons.index(lesson)
    if i and not lessons[i - 1].passed:
        before = lessons[i - 1].name
        return f"pass {before} first: python gate.py {before} --seeds 0 1 2, then set passed=True in lessons.py"
    for seed in seeds if lesson.start_from else []:
        name = f"{lesson.start_from}_seed{seed}.zip"
        if not (models / name).exists():
            return f"{lesson.name} starts from {name}, but it is not in {models}. Train {lesson.start_from} first: python gate.py {lesson.start_from} --seeds {' '.join(map(str, seeds))}"
    return ""
