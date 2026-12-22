"""Belfy's lessons, in order. Each one has a pass gate that the exam (gate.py) checks."""
from dataclasses import dataclass, field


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


LESSONS = [
    Lesson("find_bed", n_boxes=0, train_steps=1_000_000, min_success=95.0, max_hits=0.2, max_steps=80.0, env_kwargs={"senses": "v2"}, passed=True),
    Lesson("dodge_boxes", n_boxes=3, train_steps=6_000_000, min_success=90.0, max_hits=1.0, max_steps=100.0, passed=True,
           stack=4, ent_coef=0.01, env_kwargs={"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0}),
    Lesson("gentle_flying", n_boxes=3, train_steps=6_000_000, min_success=98.0, max_hits=0.20, max_steps=120.0, passed=False,
           stack=4, ent_coef=0.01, env_kwargs={"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0}, start_from="dodge_boxes"),
    Lesson("many_rooms", n_boxes=3, train_steps=6_000_000, min_success=98.0, max_hits=0.20, max_steps=120.0, passed=False,
           stack=4, ent_coef=0.01, env_kwargs={"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0, "room_sizes": True}, start_from="gentle_flying"),
]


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
