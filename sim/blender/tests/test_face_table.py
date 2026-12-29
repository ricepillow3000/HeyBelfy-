import face_table as T


def answered(mood, said, look="a"):
    shot = {"mood": mood, "look": look, "pose": "stand", "away": 0.9, "angle": 20, "room": "bright"}
    return shot, {"raw": said, "feeling": {"surprised": "neutral", None: "no_face"}.get(said, said), "score": 0.9}


def test_no_test_view_was_used_to_shape_the_faces():
    shaped, tested = T.shots(T.SHAPE), T.shots(T.TEST)
    assert T.SHAPE["house"] != T.TEST["house"]
    for key in ("away", "angle"):
        assert not {s[key] for s in shaped} & {s[key] for s in tested}
        assert not {s[key] for s in tested} & set(T.HALF_DRAWN[key])


def test_the_test_has_as_many_pictures_as_the_plan_says():
    shots = T.shots(T.TEST)
    assert len(shots) == len({s["out"] for s in shots}) == 480
    for look in "ab":
        for mood in T.RIGHT:
            assert sum(s["look"] == look and s["mood"] == mood for s in shots) == 48


def test_a_face_is_readable_only_when_she_is_surely_right_more_than_half_the_time():
    assert T.readable([answered("sad", "sad")] * 34 + [answered("sad", "neutral")] * 14)
    assert not T.readable([answered("sad", "sad")] * 28 + [answered("sad", "neutral")] * 20)


def test_a_missed_face_counts_as_wrong():
    assert not T.readable([answered("happy", "happy")] * 24 + [answered("happy", None)] * 24)


def test_the_report_says_no_for_a_person_whose_face_she_cannot_read():
    rows = [answered("sad", "sad", "a")] * 48 + [answered("sad", "neutral", "b")] * 48 + [answered("tired", "neutral", "a")] * 48
    text = T.bar(rows)
    assert "| a | sad | 48/48 | 92.6% to 100.0% | yes |" in text
    assert "| b | sad | 0/48 | 0.0% to 7.4% | no |" in text
    assert "| a | tired | no word for it | | no |" in text
