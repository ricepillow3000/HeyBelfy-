import pathlib
import re

WORKFLOW = pathlib.Path(__file__).resolve().parents[2] / ".github" / "workflows" / "agent-automerge.yml"


def test_auto_merge_runs_on_john_branches_only():
    wf = WORKFLOW.read_text(encoding="utf-8")
    assert "claude/" not in wf, "John's rule: no claude in branch names. Auto-merge should look for john/ branches"
    prefixes = re.findall(r"""(?:startsWith\([^,]+,\s*'|startswith\(")([^'"]+)""", wf)
    assert len(prefixes) == 3, f"the gate, the merge job and the PR lookup each check the branch start: {prefixes}"
    assert set(prefixes) == {"john/"}, f"every branch check should say john/: {prefixes}"
