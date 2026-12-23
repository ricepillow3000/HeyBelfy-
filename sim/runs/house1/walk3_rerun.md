# HB-390: how to rerun every number

Brain: `C:/Users/john4/Claude/Projects/HeyBelfy/sim/models/house_safe_seed0.zip`, not in git.
sha256 `bb57540a16115233e7f0e20042d2f882eb273d095d5643a27d68967a2af99225` (printed by `sha256sum`).
Python: `sim/.venv/Scripts/python.exe`, always with `< /dev/null`. Run everything from `sim/runs/house1`.
Every run uses `PLANNER=map GOVERN=ahead LIDAR_RAYS=36 LIDAR_RANGE=6`. Below, `BRAIN` is the path above.

Code: old code is commit `dadbca2`, the fix is commit `dfcbf7d`.

## Checks (RED, then GREEN)

RED: the new checks from `dfcbf7d` against the old code.

```
git checkout dadbca2 -- sim/runs/house1/mapper.py sim/runs/house1/split.py
python -m pytest -q -p no:cacheprovider test_mapper.py test_split.py -k "squeeze or backs_off or walkers_stay_out or speed_rule_still"
git checkout dfcbf7d -- sim/runs/house1/mapper.py sim/runs/house1/split.py
```

Output: `walk3_red.txt` (4 failed). The same command on the fix: `walk3_green.txt` (4 passed).

## Practice houses 10000-10059 (every choice was made here, never on VALID)

```
WALKERS=4 LV=9 N=60 FLY=1 python practice_walk.py BRAIN
WALKERS=4 LV=10 N=60 FLY=1 python practice_walk.py BRAIN
```

Run once on `dfcbf7d` and once on `dadbca2`.

- `walk3_practice_L9.txt`, `walk3_practice_L10.txt`: the fix. These came from a scratch loop that calls
  `split.fly` and `split.trip_line` on houses 10000-10059, which is what `practice_walk.py` does with `FLY=1`.
  `practice_walk.py` adds walkers, speeds and timing after each trip line, so compare the trip line part.
- `walk3_practice_old_L10.txt`: old code, same scratch loop.
- `walk3_practice_old_L9.txt`: old code, printed by `WALKERS=4 LV=9 N=60 python walk_why.py BRAIN` at `dadbca2`.
  Its trip lines carry extra time split fields after `person_hard=`.

## Walking off changes nothing

```
PEOPLE=4 LEVELS=9 python split.py BRAIN > walk3_regress_valid_L9.txt
PEOPLE=4 LEVELS=10 python split.py BRAIN > walk3_regress_valid_L10.txt
diff <(grep ^trip walk2_regress_valid_L9.txt) <(grep ^trip walk3_regress_valid_L9.txt)
diff <(grep ^trip walk2_regress_valid_L10.txt) <(grep ^trip walk3_regress_valid_L10.txt)
```

## The judge, VALID 2000-2199, each scored once

```
WALKERS=4 LEVELS=9 TRIPS=walk3_trips/L9 python split.py BRAIN > walk3_valid_L9.txt
WALKERS=4 LEVELS=10 TRIPS=walk3_trips/L10 python split.py BRAIN > walk3_valid_L10.txt
```

The level 10 run was stopped at the deadline after 31 of 200 houses, so it has no score. Its printout is `walk3_valid_L10_stopped_early.txt`.

Only the filmed trip files are kept in git. Every other trip file comes back by rerunning the line above.

## Pictures

```
godot --headless --path sim/godot --import
python film_people.py walk3_valid_L9.txt walk3_trips/L9/L9_seed2000.json walk3_pictures
python film_people.py walk3_valid_L9.txt walk3_trips/L9/L9_seed2143.json walk3_pictures
```

## Not proven

Numbers from scratch scripts that are not in this branch are diagnosis only: the sense knockout runs, the
person growth tries other than 0.45 m and the earlier give way tries.

## Giving people room (walk4, commit `fb3b2f3`)

The plan is the last line of `PREREG.md`, pushed before the judge flew. Old code is `dadbca2`, before is `2f119b6`.
`practice_walk.py` gained `FROM`, so copy it into the older two before running them.

```
WALKERS=4 LV=9 FROM=10100 N=40 FLY=1 python practice_walk.py BRAIN
python -m pytest -q -p no:cacheprovider test_split.py -k "never_leans or drift_back or speed_rule or feelers"
```

- `walk4_judge_fix_L9.txt`, `walk4_judge_before_L9.txt`, `walk4_judge_old_L9.txt`: the judge, houses 10100-10139.
- `walk4_practice_L9.txt`: the houses it was tuned on, 10000-10059. It came from a scratch copy of the same rule. The commit
  gives the same trip lines on 10000-10009. `walk4_practice_first_try_L9.txt` is the version I dropped.
- `walk4_practice_L10_20.txt`: level 10, houses 10000-10019, flown on the commit after the judge. Not judged.
- `walk4_red.txt`, `walk4_green.txt`: the two new tests failing on `2f119b6`, then passing.
