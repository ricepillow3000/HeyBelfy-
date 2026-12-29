import argparse
import ast
import contextlib
import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import NamedTuple

BOOK = Path(__file__).with_name("score_book.json")
PRACTICE_FILE = re.compile(r"(practi[sc]e|train)(_\w+)?\.py")
PRACTICE_CALLS = {"learn", "backward"}
PHYSICS_FOLDERS, BODY_CODE, BODY_FILES = {"real_body", "sim_to_real"}, "bodies.py", ("body.json", "outline.json")
STUCK_AFTER = 3


class Refused(Exception):
    pass


class Job(NamedTuple):
    idea: str
    seed: str
    recipe: str
    physics: str


def need(ok, why):
    if not ok:
        raise Refused(why)


def called(node):
    return getattr(node.func, "attr", getattr(node.func, "id", "")) if isinstance(node, ast.Call) else ""


def read(path):
    return ast.parse(Path(path).read_text(encoding="utf-8-sig"))


def is_practice(script):
    if script.name.startswith(("test_", "check_")):
        return False
    if PRACTICE_FILE.fullmatch(script.name):
        return True
    try:
        return any(called(node) in PRACTICE_CALLS for node in ast.walk(read(script)))
    except (OSError, SyntaxError, ValueError):
        return False


def code_of(script):
    sims = [folder for folder in script.parents if folder.name == "sim"][:1]
    shelves = [sorted(script.parent.rglob("*.py")), sorted(path for sim in sims for spot in ("python/*.py", "runs/*/*.py") for path in sim.glob(spot))]
    found, todo = {}, [script]
    while todo:
        path = todo.pop()
        if path in found:
            continue
        found[path] = read(path)
        for node in ast.walk(found[path]):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for name in {part for word in [getattr(node, "module", None) or "", *(a.name for a in node.names)] for part in word.split(".")}:
                    todo += next(filter(None, ([p for p in shelf if p.stem == name] for shelf in shelves)), [])
    return found


def settings_of(tree, words):
    ask = argparse.ArgumentParser()
    for node in ast.walk(tree):
        if called(node) == "add_argument":
            how = {"type": {"int": int, "float": float}.get(getattr(k.value, "id", ""), str) for k in node.keywords if k.arg == "type"}
            for k in node.keywords:
                if k.arg in ("default", "nargs", "action", "dest", "const", "required"):
                    how[k.arg] = ast.literal_eval(k.value)
            ask.add_argument(*[ast.literal_eval(a) for a in node.args], **how)
    return vars(ask.parse_args(words))


def looked_up(code, said):
    tables = {}
    for node in (n for tree in code.values() for n in ast.walk(tree)):
        if called(node) == "get" and node.args:
            table, key, other = node.func.value, node.args[0], node.args[1:]
        elif isinstance(node, ast.Subscript):
            table, key, other = node.value, node.slice, []
        else:
            continue
        word = getattr(key, "attr", "") or ("name" if getattr(key, "id", "") == "name" else "")
        if isinstance(table, ast.Name) and word in said:
            tables[table.id] = said[word], ast.unparse(Plain({}).visit(other[0])) if other else "nothing"
    return tables


class Plain(ast.NodeTransformer):
    def __init__(self, tables):
        self.tables, self.picked = tables, []

    def visit_Expr(self, node):
        return ast.Pass() if isinstance(node.value, ast.Constant) else self.generic_visit(node)

    def visit_Call(self, node):
        self.generic_visit(node)
        if called(node) == "dict" and not node.args and all(k.arg for k in node.keywords):
            return ast.Dict([ast.Constant(k.arg) for k in node.keywords], [k.value for k in node.keywords])
        return node

    def visit_Assign(self, node):
        self.generic_visit(node)
        name = getattr(node.targets[0], "id", "")
        if name in self.tables and isinstance(node.value, ast.Dict):
            word, other = self.tables[name]
            mine = [ast.unparse(v) for k, v in zip(node.value.keys, node.value.values) if getattr(k, "value", None) == word]
            self.picked.append((mine or [other])[-1])
            return ast.Pass()
        return node


def numbers(value):
    if isinstance(value, dict):
        return {k: numbers(v) for k, v in value.items() if not (isinstance(v, str) and " " in v)}
    return [numbers(v) for v in value] if isinstance(value, list) else value


def print_of(parts):
    return hashlib.sha256("\n\n".join(sorted(set(parts))).encode()).hexdigest()[:12]


def job_of(words):
    script = Path(words[0]).resolve()
    try:
        code = code_of(script)
        said = settings_of(code[script], words[1:])
        tables = looked_up(code, said)
        idea, seed = str(said.pop("name")), str(said.pop("seed"))
    except (Exception, SystemExit) as why:
        raise Refused(f"{script.name} is practice, but I can't tell which idea and seed it is ({type(why).__name__}: {why}). Give the script a `name` and a `seed` with argparse, and start it straight from the queue.") from why
    recipe, physics = [], []
    for path, tree in code.items():
        plain = Plain(tables)
        text = ast.unparse(plain.visit(tree))
        recipe += plain.picked
        if path.parent.name in PHYSICS_FOLDERS or path.name == BODY_CODE:
            physics += [text, *(json.dumps(numbers(json.loads((path.parent / n).read_text(encoding="utf-8"))), sort_keys=True) for n in BODY_FILES if (path.parent / n).is_file())]
        else:
            recipe.append(text)
    return Job(idea, seed, print_of([*recipe, json.dumps({k: float(v) if type(v) is int else v for k, v in said.items()}, sort_keys=True)]), print_of(physics))


@contextlib.contextmanager
def opened():
    lock = sqlite3.connect(f"{BOOK}.lock", timeout=60, isolation_level=None)
    try:
        lock.execute("BEGIN EXCLUSIVE")
        book = json.loads(BOOK.read_text(encoding="utf-8"))
        before = json.dumps(book)
        yield book
        if json.dumps(book) != before:
            fresh = BOOK.with_suffix(".tmp")
            fresh.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
            os.replace(fresh, BOOK)
    finally:
        lock.close()


def row_of(book, idea, world):
    return next((r for r in book["ideas"] if (r["idea"], r["world"]) == (idea, world)), None)


def open_row(book, idea, world):
    row = row_of(book, idea, world)
    need(row, f'`{idea}` has no row in "{world}".')
    need(row["verdict"] == "open", f'`{idea}` is already {row["verdict"]} in "{world}". A settled row stays settled.')
    return row


def open_world(book, world):
    need(world in book["worlds"], f'I don\'t know a world called "{world}". Add it with `score_book.py world` first.')
    broken, replaced = (book["worlds"][world][why] for why in ("broken", "replaced"))
    need(not broken, f'The simulator in "{world}" is broken: {broken} Nothing practised there counts. Use the fixed one.')
    need(not replaced, f'"{world}" is replaced: {replaced} Its scores stay as history. Practise in the newer world.')


def story(row):
    scores = ", ".join(f"seed {r['seed']} got {r['score']}" for r in row["runs"]) or "not recorded"
    return (f'`{row["idea"]}` already failed in "{row["world"]}".\n'
            f'  What it tried: {row["change"]}\n  Scores: {scores}\n  It needed: {row["pass_line"]}\n  Why it failed: {row["reason"]}\n  Proof: {row["proof"]}\n'
            "  How it may come back: fix the body or the physics for real, then add a new row that says what changed. Or change the recipe and give it a new name and its own pass line.")


def not_failed_here(book, idea, world, recipe=None):
    for row in book["ideas"]:
        if row["world"] == world and row["verdict"] == "failed":
            need(row["idea"] != idea, story(row))
            need(recipe not in row["recipes"], f"`{idea}` is the same recipe as `{row['idea']}` under a new name. {story(row)}")


def not_stuck(book, row):
    def plain(belief):
        return " ".join(belief.lower().split())

    if row["tests_belief"] or not plain(row["belief"]):
        return
    failed = []
    for other in book["ideas"]:
        if other["world"] == row["world"] and plain(other["belief"]) == plain(row["belief"]):
            failed = [] if other["verdict"] == "passed" else failed + [other["idea"]] * (other["verdict"] == "failed" and not other["tests_belief"])
    need(len(failed) < STUCK_AFTER, f'Stuck: {", ".join(failed)} all failed in "{row["world"]}", and all of them believed "{row["belief"]}". Test that belief itself first, in a row added with --tests-belief. `{row["idea"]}` may run once that row passes.')


def check(words):
    script = Path(words[1].replace(".", "/") + ".py" if words[0] == "-m" else words[0])
    if not is_practice(script):
        return
    job = job_of([script, *words[2 if words[0] == "-m" else 1:]])
    with opened() as book:
        world = next((name for name, w in book["worlds"].items() if job.physics == w["physics"]), None)
        need(world, f"I don't know this body and physics yet (fingerprint {job.physics}). If they really changed, name the new world and say what changed with `score_book.py world`, then add a row for `{job.idea}` in it.")
        open_world(book, world)
        not_failed_here(book, job.idea, world, job.recipe)
        row = row_of(book, job.idea, world)
        need(row and row["pass_line"].strip(), f'`{job.idea}` has no row with a pass line in "{world}". Write what counts as a pass first, with `score_book.py add`.')
        need(job.seed in map(str, row["seeds"]), f"Seed {job.seed} isn't planned for `{job.idea}`. Its planned seeds are {row['seeds']}.")
        old = next((r for r in book["ideas"] if r["world"] != world and r["verdict"] in ("failed", "void") and job.recipe in r["recipes"]), None)
        need(not old or row["what_changed"].strip(), old and f"`{job.idea}` is the same recipe as `{old['idea']}`, which is {old['verdict']} in \"{old['world']}\". Its row has to say what changed since then.")
        not_stuck(book, row)
        if job.recipe not in row["recipes"]:
            row["recipes"].append(job.recipe)


def add_world(book, said):
    need(said.changed.strip(), "Say what is new about this body or physics.")
    need(said.name not in book["worlds"], f'"{said.name}" is already in the book.')
    physics = job_of(said.job).physics
    same = [name for name, w in book["worlds"].items() if physics == w["physics"]]
    need(not same, f"Nothing changed: this is the same body and physics as {same}.")
    book["worlds"][said.name] = {"physics": physics, "changed": said.changed, "broken": "", "replaced": ""}


def add_idea(book, said):
    open_world(book, said.world)
    not_failed_here(book, said.idea, said.world)
    need(not row_of(book, said.idea, said.world), f'`{said.idea}` already has a row in "{said.world}".')
    need(said.change.strip() and said.pass_line.strip() and said.belief.strip(), "A row needs the one change, a pass line and the belief behind it.")
    before = [f'"{r["world"]}"' for r in book["ideas"] if r["idea"] == said.idea and r["verdict"] in ("failed", "void")]
    need(not before or said.what_changed.strip(), f"`{said.idea}` was tried in {', '.join(before)}. Say what changed since then with --what-changed.")
    book["ideas"].append(dict(idea=said.idea, change=said.change, world=said.world, recipes=[], pass_line=said.pass_line, seeds=said.seeds, belief=said.belief,
                              tests_belief=said.tests_belief, what_changed=said.what_changed, runs=[], verdict="open", reason="", proof=""))


def add_score(book, said):
    row = open_row(book, said.idea, said.world)
    need(said.seed in row["seeds"], f"Seed {said.seed} isn't planned for `{said.idea}`.")
    need(said.seed not in [r["seed"] for r in row["runs"]], f"Seed {said.seed} of `{said.idea}` already has a score. The first one counts.")
    row["runs"].append(dict(seed=said.seed, score=said.score, trips=said.trips, note=said.note))


def settle(book, said):
    row = open_row(book, said.idea, said.world)
    need(said.reason.strip() and said.proof.strip(), "Say why, and where the proof is.")
    missing = set(row["seeds"]) - {r["seed"] for r in row["runs"]}
    need(said.verdict == "failed" or not missing, f"`{said.idea}` can't pass before seeds {sorted(missing)} have a score.")
    row.update(verdict=said.verdict, reason=said.reason, proof=said.proof)
    book["ideas"].remove(row)
    book["ideas"].append(row)


def replace(book, said):
    open_world(book, said.world)
    need(said.reason.strip(), "Say why this world is replaced.")
    book["worlds"][said.world]["replaced"] = said.reason


def void(book, said):
    need(said.world in book["worlds"] and not book["worlds"][said.world]["broken"], f'"{said.world}" isn\'t a world I can mark broken.')
    need(said.reason.strip(), "Say what is broken in this simulator.")
    book["worlds"][said.world]["broken"] = said.reason
    for row in book["ideas"]:
        if row["world"] == said.world:
            row.update(verdict="void", reason=f"{said.reason} It was {row['verdict']} before that. {row['reason']}".strip())


def crown(book, said):
    open_world(book, said.world)
    row, brain, now = row_of(book, said.idea, said.world), Path(said.brain).resolve(), book["best"].get(said.world)
    need(row and row["verdict"] == "passed", f'`{said.idea}` hasn\'t passed its line in "{said.world}", so its brain can\'t be the best.')
    run = next((r for r in row["runs"] if r["seed"] == said.seed), None)
    need(run, f"Seed {said.seed} of `{said.idea}` has no score.")
    need(brain.is_file(), f"There is no brain at {brain}.")
    before = [now, *now["before"]] if now else []
    need(brain.as_posix() not in [old["brain"] for old in before], f"{brain} is already the file of an older best brain. Save the new one beside it.")
    if now:
        need(run["trips"] == now["trips"], f"`{said.idea}` flew other trips than `{now['idea']}`. Fly both on the same trips first.")
        need(run["score"] > now["score"], f"`{said.idea}` got {run['score']} and `{now['idea']}` got {now['score']} on the same trips. The best brain stays.")
    book["best"][said.world] = dict(idea=said.idea, seed=said.seed, score=run["score"], trips=run["trips"], brain=brain.as_posix(),
                                    before=[{k: v for k, v in old.items() if k != "before"} for old in before])


def ask_for(words):
    ask = argparse.ArgumentParser(prog="score_book.py")
    jobs = ask.add_subparsers(required=True)

    def job(name, does, *plain):
        new = jobs.add_parser(name)
        new.set_defaults(does=does)
        for word in plain:
            new.add_argument(word)
        return new

    world = job("world", add_world, "name")
    world.add_argument("--changed", required=True)
    world.add_argument("--job", required=True, nargs=argparse.REMAINDER)
    idea = job("add", add_idea, "idea", "world")
    for word in ("--change", "--pass-line", "--belief"):
        idea.add_argument(word, required=True)
    idea.add_argument("--seeds", type=int, nargs="+", required=True)
    idea.add_argument("--what-changed", default="")
    idea.add_argument("--tests-belief", action="store_true")
    score = job("score", add_score, "idea", "world")
    score.add_argument("seed", type=int)
    score.add_argument("score", type=float)
    score.add_argument("--trips", required=True)
    score.add_argument("--note", default="")
    end = job("settle", settle, "idea", "world")
    end.add_argument("verdict", choices=("passed", "failed"))
    end.add_argument("--proof", required=True)
    for each in (end, job("void", void, "world"), job("replace", replace, "world")):
        each.add_argument("--reason", required=True)
    best = job("best", crown, "idea", "world")
    best.add_argument("seed", type=int)
    best.add_argument("brain")
    return ask.parse_args(words)


def main(words):
    try:
        if words[:1] == ["check"]:
            check(words[1:])
        else:
            said = ask_for(words)
            with opened() as book:
                said.does(book, said)
    except (Refused, OSError, ValueError) as why:
        print(f"REFUSED by the score book: {why}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
