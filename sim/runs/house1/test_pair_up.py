import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pair_up

WITH = """settings: x
trip seed=1 end=landed steps=5/9 hard=0 left=0.20m people=4 touch=0 person_hard=0
trip seed=2 end=clock steps=9/9 hard=0 left=3.00m people=4 touch=7 person_hard=0
trip seed=3 end=landed steps=6/9 hard=0 left=0.20m people=4 touch=2 person_hard=0
trip seed=4 end=clock steps=9/9 hard=0 left=2.00m people=4 touch=0 person_hard=0
"""
WITHOUT = """settings: y
trip seed=1 end=landed steps=5/9 hard=0 left=0.20m
trip seed=2 end=landed steps=7/9 hard=0 left=0.20m
trip seed=3 end=clock steps=9/9 hard=0 left=1.00m
trip seed=4 end=landed steps=8/9 hard=0 left=0.20m
"""


def test_each_house_is_paired_by_seed_and_sorted_by_what_changed(tmp_path):
    a, b = tmp_path / "with.txt", tmp_path / "without.txt"
    a.write_text(WITH)
    b.write_text(WITHOUT)
    assert pair_up.pairs(a, b) == {"landed both": [1], "lost with people": [2, 4], "won with people": [3], "missed both": []}
    assert pair_up.touched(a, [2, 4]) == [2]
