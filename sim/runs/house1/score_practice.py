import os, sys, runpy, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
import homes
import stable_baselines3

homes.PRACTICE = range(10000, 10040)
os.environ.setdefault("SEEDS", "PRACTICE")
if "dqn" in pathlib.Path(sys.argv[1]).name:
    stable_baselines3.PPO = stable_baselines3.DQN
runpy.run_path(str(HERE / "split.py"), run_name="__main__")
