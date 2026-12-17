import os
os.environ["PLANNER"] = "map"
import train_plan, homes, mapper


def test_training_with_own_map_plans_on_her_feeler_map():
    h = homes.make_home(10000, 9)
    env = train_plan.PlannedEnv(senses="v2", homes=[{**h, "boxes": homes.boxes(h).tolist()}])
    env.reset(seed=1)
    env.step(0)
    assert isinstance(env.plan, mapper.FeelerMap)
    assert (env.plan.grid == mapper.OPEN).any(), "her feelers must fill the map while she trains"
