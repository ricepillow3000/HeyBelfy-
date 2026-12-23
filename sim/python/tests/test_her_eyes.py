import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import her_eyes


def test_the_face_belongs_to_the_one_in_front_not_the_one_hiding_behind():
    eye, people = [2.2979, 4.267, -26.4443], [{"at": [2.4, 3.6052, 3.1416]}, {"at": [2.5305, 2.8258, 3.1416]}]
    side = math.radians(-5.6)
    assert her_eyes.whose(eye, people, math.sin(side), math.cos(side), 0.57) == 0
    assert her_eyes.whose(eye, people, math.sin(side), math.cos(side), 1.5) == 1


def test_the_face_belongs_to_the_one_on_that_side():
    eye, people = [2.0, 1.0, math.pi / 2], [{"at": [1.0, 2.0, 0.0]}, {"at": [3.0, 2.0, 0.0]}]
    assert [her_eyes.whose(eye, people, side * math.sqrt(0.5), math.sqrt(0.5), 1.2) for side in (1, -1)] == [0, 1]
