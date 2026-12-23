import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]
FIRMWARE = ROOT / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino"
PARTS = ROOT / "sim" / "godot" / "belfy_parts.gd"


def test_godot_flaps_use_her_firmwares_own_numbers():
    ino, gd = FIRMWARE.read_text(encoding="utf-8"), PARTS.read_text(encoding="utf-8")
    ours = dict(re.findall(r"^const ([A-Z_]+) := (.+)$", gd, re.M))
    for name in ("FLAP_HZ", "POWER_SHARE", "REAR_LAG", "RAMP_PER_S"):
        real = re.search(rf"const float {name} = ([0-9.]+)f;", ino).group(1)
        assert float(ours[name]) == float(real), f"{name} is {ours[name]} in belfy_parts.gd but {real} in her firmware; copy the firmware's"
    signs = [int(s) for s in re.search(r"int SERVO_DIR\[4\] = \{(.+?)\};", ino).group(1).split(",")]
    assert [int(s) for s in ours["SERVO_DIR"].strip("[]").split(",")] == signs
