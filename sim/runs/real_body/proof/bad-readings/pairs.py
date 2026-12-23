"""The change from no bad readings, house by house. Run: python pairs.py trips.jsonl"""
import collections
import json
import pathlib
import statistics
import sys

COLUMNS = ("backing", "backing, nothing near", "touches", "touches going backward", "floor m2")
trips = collections.defaultdict(dict)
for line in pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    trips[row["code"], row["rate"]][row["house"]] = row
for (code, rate), houses in trips.items():
    if not rate:
        continue
    clean = trips["pretend" if code == "pretend" else "ino", 0.0]
    print(f"{code}, bad rate {rate:g} minus no bad readings, {len(houses)} houses:")
    for name in COLUMNS:
        change = [row[name] - clean[house][name] for house, row in houses.items()]
        print(f"  {name} {statistics.mean(change):+.2f} (+-{statistics.stdev(change) / len(change) ** 0.5:.2f})")
