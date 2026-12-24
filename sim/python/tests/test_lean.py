import subprocess
import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2]
PYTHON, BLENDER = str(SIM / "python"), str(SIM / "blender")
BLENDER_READS = ("camera compute_device_type default_value denoiser device engine file_format filepath gradient_type hide_render lens levels "
                 "material_index operation position render_levels resolution_x resolution_y rotation_euler samples smooth use "
                 "use_denoising use_nodes use_smooth view_transform active adaptive_threshold aperture_fstop denoising_input_passes energy "
                 "focus_object fps frame_end frame_start image keep_sharp motion_blur_shutter parent resolution_percentage rotation_mode scale size "
                 "target track_axis up_axis use_adaptive_sampling use_animated_seed use_dof use_motion_blur action_slot align_x caustics_reflective "
                 "caustics_refractive clip_start compositor_device data_type denoising_use_gpu diffuse_bounces falloff harden_normals interpolation "
                 "layer_name limit_method max_bounces ratio receiver_collection resolution_u sample_clamp_indirect sensor_fit shadow_soft_size shift_y transparent_max_bounces "
                 "spot_blend spot_size tail use_offset use_pass_mist use_persistent_data visible_diffuse visible_glossy visible_shadow "
                 "visible_transmission visible_volume_scatter filepath_raw width narrowness time_offset vertex_group").split()
OUTSIDE_API = {
    "options": "gymnasium calls reset(seed=..., options=...)",
    "action_space": "gymnasium and SB3 read env.action_space",
    "deterministic": "SB3 calls predict(obs, deterministic=...), so fakes take it too",
    "close_connection": "http.server reads close_connection on a request handler",
    "kw": "FakePPO takes the same keywords as SB3's PPO",
    "logger": "FakePPO.set_logger matches SB3's signature",
    "formats": "the fake configure matches SB3's configure(folder, formats)",
    "n_stack": "the fake VecFrameStack is called with n_stack=",
    "models_in_a_temp_folder": "pytest runs autouse fixtures by itself",
    "old_body": "pytest runs fixtures named in usefixtures",
    "pytestmark": "pytest reads a module's pytestmark",
    "a_clean_commit_in_a_temp_folder": "pytest runs autouse fixtures by itself",
    "a_starting_brain_in_a_temp_folder": "pytest runs autouse fixtures by itself",
    "nothing_touches_the_real_log": "pytest runs autouse fixtures by itself",
    "stand_ins": "pytest runs autouse fixtures by itself",
    "do_GET": "http.server calls a test server's handler by the request's method name",
    "do_HEAD": "http.server calls a test server's handler by the request's method name",
    "log_message": "http.server calls it to log, the test servers keep quiet",
}
SAFE_ENOUGH = {
    "S101": "pytest needs assert",
    "S310": "the fetch starts only from https urls, and every file is pinned by sha256 in textures.json",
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
