import pytest

import belfy_env


@pytest.fixture
def old_body(monkeypatch):
    """Her body before HB-129: 0.15 m radius, 0.5 m/s top speed, 0.2 m/s soft landing. For checks whose boxes and gaps were measured for it."""
    for name, value in (("RADIUS", 0.15), ("MAX_SPEED", 0.5), ("GENTLE_SPEED", 0.2)):
        monkeypatch.setattr(belfy_env, name, value)
