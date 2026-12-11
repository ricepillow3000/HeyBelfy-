import pathlib

PROMPT = pathlib.Path(__file__).resolve().parents[1] / "prompts" / "pc-godot.md"


def test_my_pc_prompt_is_in_the_repo_with_godot_steps_and_safety():
    assert PROMPT.exists(), "keep John's PC master prompt at docs/prompts/pc-godot.md so the PC gets it with git pull"
    text = PROMPT.read_text(encoding="utf-8")
    for must in ("Running Godot on this PC", "--headless", "--shot=", "Safety:", "Nothing from the webcam ever leaves this PC"):
        assert must in text, f"the PC prompt lost: {must}"
