from src.formatters import final_score, persian_digits


def match(status, goals, score=None):
    return {
        "fixture": {"status": {"short": status}},
        "goals": goals,
        "score": score or {},
    }


def test_regular_time_score():
    assert final_score(match("FT", {"home": 2, "away": 1})) == ("۲ - ۱", None)


def test_extra_time_uses_extra_time_score():
    item = match(
        "AET",
        {"home": 2, "away": 1},
        {"fulltime": {"home": 1, "away": 1}, "extratime": {"home": 2, "away": 1}},
    )
    assert final_score(item) == ("۲ - ۱", "وقت اضافه")


def test_penalty_score_is_shown_separately():
    item = match(
        "PEN",
        {"home": 1, "away": 1},
        {"extratime": {"home": 1, "away": 1}, "penalty": {"home": 5, "away": 4}},
    )
    assert final_score(item) == ("۱ - ۱", "پنالتی ۵ - ۴")


def test_persian_digit_conversion():
    assert persian_digits("08:30") == "۰۸:۳۰"
