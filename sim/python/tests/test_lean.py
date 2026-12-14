import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2]
PYTHON, BLENDER = str(SIM / "python"), str(SIM / "blender")
BLENDER_READS = ("camera compute_device_type default_value denoiser device engine file_format filepath gradient_type lens levels "
                 "material_index operation position render_levels resolution_x resolution_y rotation_euler samples smooth use "
                 "use_denoising use_nodes use_smooth view_transform").split()
OUTSIDE_API = {
    "options": "gymnasium calls reset(seed=..., options=...)",
    "action_space": "gymnasium and SB3 read env.action_space",
    "deterministic": "SB3 calls predict(obs, deterministic=...), so fakes take it too",
    "kw": "FakePPO takes the same keywords as SB3's PPO",
    "logger": "FakePPO.set_logger matches SB3's signature",
    "formats": "the fake configure matches SB3's configure(folder, formats)",
    "n_stack": "the fake VecFrameStack is called with n_stack=",
    "models_in_a_temp_folder": "pytest runs autouse fixtures by itself",
}
SAFE_ENOUGH = {
    "S101": "pytest needs assert",
    "S603": "every subprocess call passes a fixed list and never a shell",
    "S607": "tests start git, godot and blender by name on purpose",
}


def tool(name, *args):
    pytest.importorskip(name, reason="install the pinned tools: pip install -r sim/python/requirements.txt")
    return subprocess.run([sys.executable, "-m", name, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL)


def test_no_unused_imports_variables_functions_or_settings():
    ruff = tool("ruff", "check", "--isolated", "--no-cache", "--select", "F,B007", "--output-format", "concise", PYTHON, BLENDER)
    python = tool("vulture", PYTHON, "--min-confidence", "60", "--ignore-names", ",".join(OUTSIDE_API))
    blender = tool("vulture", BLENDER, "--min-confidence", "60", "--ignore-names", ",".join(BLENDER_READS))
    assert ruff.returncode == python.returncode == blender.returncode == 0, (
        "This code is never used. Delete it, or use it in this same change. Only a name an outside API needs goes in "
        "OUTSIDE_API (gymnasium, SB3, pytest) or BLENDER_READS in tests/test_lean.py, with the reason:\n" + ruff.stdout + python.stdout + blender.stdout)


def test_no_unsafe_calls():
    ruff = tool("ruff", "check", "--isolated", "--no-cache", "--select", "S", "--ignore", ",".join(SAFE_ENOUGH), "--output-format", "concise", PYTHON, BLENDER)
    assert ruff.returncode == 0, (
        "This call is unsafe (eval, exec, pickle, a shell, a network call, a secret, a temp path). Load only our own files "
        "with json, pass subprocess a fixed list, and keep secrets out of the code:\n" + ruff.stdout)


def test_no_copied_blocks():
    seen = defaultdict(list)
    for script in [*Path(PYTHON).glob("*.py"), *Path(BLENDER).glob("*.py")]:
        rows = [(n, line.strip()) for n, line in enumerate(script.read_text(encoding="utf-8").splitlines(), 1) if line.strip() and not line.strip().startswith(("#", "import ", "from "))]
        for k in range(len(rows) - 3):
            seen[tuple(line for _, line in rows[k:k + 4])].append(f"{script.name}:{rows[k][0]}")
    copies = [places for places in seen.values() if len(places) > 1]
    assert not copies, f"These 4 lines are copied: {copies}. Move them into one small function and call it from each place"
