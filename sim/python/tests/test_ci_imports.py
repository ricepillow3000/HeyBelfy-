import ast
import pathlib

HEAVY = {"stable_baselines3", "torch", "train"}
TESTS = pathlib.Path(__file__).parent


def heavy_top_imports(path):
    """Top-level imports in one test file that CI cannot load."""
    found = []
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        found += [(node.lineno, n) for n in names if n.split(".")[0] in HEAVY]
    return found


def test_no_test_file_imports_the_training_library_at_the_top():
    bad = [f"{p.name}:{line} imports {name}" for p in sorted(TESTS.glob("*.py")) for line, name in heavy_top_imports(p)]
    assert not bad, (
        "CI has no torch or stable_baselines3, so pytest stops while collecting these files: "
        "move the import into the test with pytest.importorskip\n" + "\n".join(bad))
