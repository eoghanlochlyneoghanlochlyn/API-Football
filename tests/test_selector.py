from datetime import date

from src.selector import (
    filter_final_results,
    filter_fixtures_window,
    is_included_competition,
    is_priority_team,
    normalize_name,
)


def fixture(fid, kickoff, league="Premier League", country="England", home="Liverpool", away="Arsenal", status="NS"):
    return {
        "fixture": {"id": fid, "date": kickoff, "status": {"short": status}},
        "league": {"name": league, "country": country},
        "teams": {
            "home": {"id": 40 if home == "Liverpool" else None, "name": home},
            "away": {"id": 42 if away == "Arsenal" else None, "name": away},
        },
    }


def test_normalize_removes_accents_and_punctuation():
    assert normalize_name("Atlético Madrid") == "atletico madrid"


def test_priority_team_matches_provider_id_not_display_name():
    assert is_priority_team({"id": 33, "name": "Manchester United"})
    assert is_priority_team({"id": 530, "name": "Atletico Madrid"})
    assert not is_priority_team({"id": 99999, "name": "Inter"})
    assert not is_priority_team({"name": "Inter"})
    assert not is_priority_team({"id": None, "name": "Liverpool"})


def test_el_salvador_inter_name_collision_is_rejected():
    # The club name alone must never make an unrelated team eligible.
    assert not is_priority_team({"id": 99999, "name": "Inter", "country": "El Salvador"})
    assert is_priority_team({"id": 505, "name": "Inter"})


def test_competition_requires_expected_country_for_ambiguous_league():
    assert is_included_competition({"name": "Premier League", "country": "England"})
    assert not is_included_competition({"name": "Premier League", "country": "Egypt"})
    assert not is_included_competition({"name": "Premier League"})


def test_fixtures_window_is_09_to_09_next_day():
    items = [
        fixture(1, "2026-12-09T08:59:00+03:30"),
        fixture(2, "2026-12-09T09:00:00+03:30"),
        fixture(3, "2026-12-10T08:59:00+03:30"),
        fixture(4, "2026-12-10T09:00:00+03:30"),
    ]
    selected = filter_fixtures_window(items, date(2026, 12, 9))
    assert [item["fixture"]["id"] for item in selected] == [2, 3]


def test_results_include_only_selected_finished_games_on_the_given_day():
    items = [
        {
            "fixture": {"id": 99, "date": "2026-12-08T18:00:00+03:30", "status": {"short": "FT"}},
            "league": {"name": "Primera Division", "country": "El Salvador"},
            "teams": {
                "home": {"id": 99999, "name": "Inter"},
                "away": {"id": 99998, "name": "Unrelated FC"},
            },
        },
        fixture(1, "2026-12-08T19:00:00+03:30", status="FT"),
        fixture(2, "2026-12-08T20:00:00+03:30", league="Friendly", country="World", home="Unknown FC", away="Other FC", status="FT"),
        fixture(3, "2026-12-08T21:00:00+03:30", status="NS"),
        fixture(4, "2026-12-07T21:00:00+03:30", status="FT"),
        fixture(5, "2026-12-08T22:00:00+03:30", status="PEN"),
    ]
    selected = filter_final_results(items, date(2026, 12, 8))
    assert [item["fixture"]["id"] for item in selected] == [1, 5]


def test_world_cup_qualifying_subcompetition_names_match_prefix():
    assert is_included_competition({"name": "World Cup - Qualification South America", "country": "World"})
