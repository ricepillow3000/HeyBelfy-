import ast
import io
import pathlib
import tokenize

BRAND_TESTS = pathlib.Path(__file__).resolve().parents[2] / "brand" / "tests"


def dead_defs(source):
    names, last = [], None
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.NAME and last != ".":
            names.append(token.string)
        if token.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT):
            last = token.string
    helpers = [n.name for n in ast.parse(source).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("test_") and not any(ast.unparse(d).split("(")[0] in ("pytest.fixture", "fixture") for d in n.decorator_list)]
    return [name for name in helpers if names.count(name) == 1]


def test_a_name_inside_a_string_or_comment_is_not_a_use():
    assert dead_defs('def _gone():\n    pass\n\nx = "_gone"\n') == ["_gone"]
    assert dead_defs("def _gone():\n    pass\n\n# _gone\n") == ["_gone"]


def test_a_name_used_as_an_attribute_is_not_a_use():
    assert dead_defs("def _gone():\n    pass\n\nx = obj._gone\n") == ["_gone"]


def test_async_and_public_helpers_are_checked_but_tests_and_decorated_ones_are_not():
    assert dead_defs("async def _load():\n    pass\n") == ["_load"]
    assert dead_defs("def helper():\n    pass\n") == ["helper"]
    assert dead_defs("def test_it():\n    pass\n") == []
    assert dead_defs("@pytest.fixture\ndef rig():\n    pass\n") == []
    assert dead_defs("@pytest.fixture(scope='module')\ndef rig():\n    pass\n") == []
    assert dead_defs("@functools.cache\ndef _gone():\n    pass\n") == ["_gone"]


def test_real_uses_count_even_inside_an_f_string():
    assert dead_defs('def _a():\n    return 1\n\nprint(f"{_a()}")\n') == []
    assert dead_defs("def _a():\n    return 1\n\nx = _a()\n") == []


def test_every_helper_in_the_brand_tests_is_used():
    dead = []
    for path in sorted(BRAND_TESTS.glob("*.py")):
        dead += [f"{path.name}: delete {name}, nothing uses it" for name in dead_defs(path.read_text(encoding="utf-8"))]
    assert dead == []
