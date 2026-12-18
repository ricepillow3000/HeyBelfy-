# Retrain Belfy with honest sight (HB-350)

Belfy now sees her nest only when it is within 2 m (`SIGHT_RANGE`, same as her feelers) and nothing blocks the straight line to it. Her old brains learned with endless sight, so she needs to practice again.

One command, from the repo root, when the computer is free:

```
cd sim/runs/house1 && GOVERN=ahead LIDAR_RAYS=36 LIDAR_RANGE=6 ../../.venv/Scripts/python.exe train_honest.py 1000000 < /dev/null > log_honest.txt 2>&1
```

- Starts from `sim/models/house_safe_seed0.zip`, saves `sim/models/house_honest_seed0.zip`.
- Practices in homes L7 to L9, seeds 10000 to 10299, with her own map and the 36 ray, 6 m LiDAR (the PR 146 setup).
- Runs on the CPU like every earlier run. Add `DEVICE=cuda` to try the graphics card.
- Progress goes to `log_honest/progress.csv`.

Score it the same way as before:

```
cd sim/runs/house1 && GOVERN=ahead PLANNER=map LIDAR_RAYS=36 LIDAR_RANGE=6 ../../.venv/Scripts/python.exe split.py ../../models/house_honest_seed0.zip 200 < /dev/null
```

Old brains, the old way: add `SIGHT_RANGE=inf` in front of any command.
