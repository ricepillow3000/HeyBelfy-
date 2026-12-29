import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


def rows(folder):
    found = map(json.loads, (folder / "flights.jsonl").read_text(encoding="utf-8").splitlines())
    return {(r["sensors"], r["pilot"], r["trouble"], r["seed"]): r for r in found}


old, new = rows(HERE.parent / "round2"), rows(HERE)
assert old.keys() == new.keys()
changed = [k for k in old if old[k] != new[k]]
print(f"{len(old)} flights, {len(old) - len(changed)} came out exactly like round 2, {len(changed)} did not")
for k in changed:
    print(*k, {name: (old[k][name], new[k][name]) for name in old[k] if old[k][name] != new[k][name]})
