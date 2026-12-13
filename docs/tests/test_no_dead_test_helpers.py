import ast
import pathlib

BRAND_TESTS = pathlib.Path(__file__).resolve().parents[2] / "brand" / "tests"


def dead_defs(source):
    tree = ast.parse(source)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    helpers = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("test_") and not any(ast.unparse(d).split("(")[0] in ("pytest.fixture", "fixture") for d in n.decorator_list)]
    return [name for name in helpers if name not in names]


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
