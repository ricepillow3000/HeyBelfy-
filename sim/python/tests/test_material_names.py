import numpy as np

from test_textures import MAPS, SETS, make_set, textures_module


def test_any_number_blender_puts_after_a_material_still_finds_its_pictures(tmp_path):
    for name in SETS:
        make_set(tmp_path, name)
    set_files = textures_module().set_files
    for seed in range(10000, 11000):
        rng = np.random.default_rng(seed)
        name, number = str(rng.choice(SETS)), int(rng.integers(1, 10 ** rng.integers(1, 6)))
        copy = f"{name}.{number:03d}"
        files = set_files(tmp_path, copy)
        assert files == {kind: tmp_path / name / f"{name}_{kind}.jpg" for kind in MAPS}, f"seed {seed}: {copy} found {files}"
        stranger = f"{name}_{rng.choice(['old', 'dark', 'x'])}.{number:03d}"
        assert set_files(tmp_path, stranger) is None, f"seed {seed}: {stranger} is its own material but got {name}'s pictures"
