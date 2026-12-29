import ast
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent
LAPTOP = HERE.parents[2] / "hardware" / "prototype-1" / "laptop"
FISH_PAGE = LAPTOP / "fish.py"
CODE = sorted(p for p in LAPTOP.glob("*.py") if not p.name.startswith("test_") and p != FISH_PAGE)
TWIN_WORDS = re.compile(r"(?i)pretend|fake|twin|wasm|emulat|localhost|loopback|127\.0\.0\.1|ipaddress")
WHICH_WORDS = re.compile(r"(?i)^(ip|host|base|url|addr|address|stream_url|port)$|\bsim\b|_sim|sim_|belfy\.local|\breal\b")
PLANTED = [
    'if "127.0.0.1" in host:\n    pass',
    'def f(args):\n    return 1 if args.ip == "belfy.local" else 2',
    'fake = 1',
    'import ipaddress',
    'flaps = self.base.startswith("http://192")',
    'speed = {"belfy.local": 0.6}[ip]',
    'while "sim" in where:\n    pass',
    'ok = [go for go in moves if not port]',
    'match host:\n    case "x":\n        pass',
]


def words(node):
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            yield n.id
        elif isinstance(n, ast.Attribute):
            yield n.attr
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            yield n.value
        elif isinstance(n, ast.alias):
            yield n.name


def choices(tree):
    for n in ast.walk(tree):
        if isinstance(n, (ast.If, ast.IfExp, ast.While, ast.Assert)):
            yield n.test
        elif isinstance(n, ast.comprehension):
            yield from n.ifs
        elif isinstance(n, ast.Match):
            yield n.subject
        elif isinstance(n, ast.Compare):
            yield n
        elif isinstance(n, ast.Subscript):
            yield n.slice
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("startswith", "endswith", "find"):
            yield n.func.value


def tells_apart(source):
    tree = ast.parse(source)
    found = [w for w in words(tree) if TWIN_WORDS.search(w)]
    found += [w for choice in choices(tree) for w in words(choice) if WHICH_WORDS.search(w)]
    return found


@pytest.mark.parametrize("source", PLANTED)
def test_the_check_catches_a_planted_question_about_which_belfy(source):
    assert tells_apart(source)


@pytest.mark.parametrize("path", CODE, ids=[p.name for p in CODE])
def test_her_laptop_code_never_asks_whether_it_talks_to_the_real_or_the_pretend_belfy(path):
    assert CODE and tells_apart(path.read_text(encoding="utf-8")) == []


def test_the_fish_page_checks_who_opens_it_but_never_which_belfy_it_chirps_to():
    tree = ast.parse(FISH_PAGE.read_text(encoding="utf-8"))
    asks = [n for n in tree.body if isinstance(n, ast.FunctionDef) and "urlopen" in words(n)]
    assert [n.name for n in asks] == ["chirp"] and tells_apart(ast.unparse(asks[0])) == []
    assert not [w for choice in choices(tree) for w in words(choice) if w in ("belfy", "ip", "belfy.local")]
