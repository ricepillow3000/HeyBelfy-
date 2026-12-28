# HeyBelfy 🦭

Meet Belfy: a floating robot seal that keeps you company. On bad days, it's easy to pull away from the people you love. She'll learn what cheers you up, and when a friend misses you, she'll come say hi. Two college friends are building her from scratch, in public.

Belfy is a **concept**. Right now she lives in a simulator while we teach her to fly. Real hardware comes later, if the numbers say go.

## What's here

| Folder | What it is |
|---|---|
| `docs/90-days.md` | **Start here.** Our 17-task checklist for the first 90 days |
| `docs/big-idea.md` | The big idea: journaling out loud to Belfy, and Belfys that help people make friends |
| `docs/roadmap.md` | Week by week: learn one skill, build one piece of Belfy |
| `docs/reality-check.md` | Honest helium, weight and battery math, plus the 30-day plan |
| `docs/workbook-draft-ideas.md` | Starter ideas for the founder workbook |
| `docs/tickets.md` | What we're working on |
| `sim/` | Digital Belfy: the Godot room and the Python learning gym ([how to run](sim/README.md)) |
| `brand/` | The Belfy logo and the checks that keep it neat |
| `site/` | The waitlist page |

## Run the checks

```bash
python3 -m pytest docs/tests brand/tests .github/scripts
```

```bash
cd sim/python && python -m pytest
```

```bash
cd site && node --test tests/*.test.mjs
```
