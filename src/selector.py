from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, time, timedelta
from typing import Any

from src.config import (
    COMPETITION_RULES,
    FINAL_STATUSES,
    FIXTURE_EXCLUDED_STATUSES,
    FIXTURES_WINDOW_HOURS,
    FIXTURES_WINDOW_START_HOUR,
    IRAN_TIMEZONE,
    PRIORITY_TEAM_IDS,
)


def normalize_name(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").casefold())
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def is_priority_team(team: dict[str, Any] | None) -> bool:
    """Select priority clubs by API-Football identity, never by display name."""
    if not isinstance(team, dict):
        return False
    try:
        team_id = int(team.get("id"))
    except (TypeError, ValueError):
        return False
    return team_id in PRIORITY_TEAM_IDS


def is_included_competition(league: dict[str, Any] | None) -> bool:
    if not isinstance(league, dict):
        return False
    league_name = normalize_name(league.get("name"))
    country = normalize_name((league.get("country") or ""))
    for rule in COMPETITION_RULES:
        names = {normalize_name(name) for name in rule.get("names", [])}
        prefixes = {normalize_name(name) for name in rule.get("prefixes", [])}
        countries = {normalize_name(name) for name in rule["countries"]}
        name_matches = league_name in names or any(league_name.startswith(prefix + " ") for prefix in prefixes)
        if name_matches and (not country or country in countries):
            return True
    return False


def is_selected_fixture(item: dict[str, Any]) -> bool:
    league = item.get("league") or {}
    teams = item.get("teams") or {}
    home = teams.get("home") or {}
    away = teams.get("away") or {}
    return (
        is_included_competition(league)
        or is_priority_team(home)
        or is_priority_team(away)
    )


def parse_fixture_datetime(item: dict[str, Any]) -> datetime | None:
    raw = ((item.get("fixture") or {}).get("date"))
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=IRAN_TIMEZONE)
        return parsed.astimezone(IRAN_TIMEZONE)
    except (TypeError, ValueError):
        return None


def fixtures_window(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(
        day,
        time(FIXTURES_WINDOW_START_HOUR, 0),
        tzinfo=IRAN_TIMEZONE,
    )
    end = start + timedelta(hours=FIXTURES_WINDOW_HOURS)
    return start, end


def filter_fixtures_window(items: list[dict[str, Any]], day: date) -> list[dict[str, Any]]:
    start, end = fixtures_window(day)
    selected: dict[str, dict[str, Any]] = {}
    for item in items:
        if not is_selected_fixture(item):
            continue
        status = str(((item.get("fixture") or {}).get("status") or {}).get("short") or "").upper()
        if status in FIXTURE_EXCLUDED_STATUSES:
            continue
        kickoff = parse_fixture_datetime(item)
        if kickoff is None or not (start <= kickoff < end):
            continue
        fixture_id = str((item.get("fixture") or {}).get("id") or "")
        if fixture_id:
            selected[fixture_id] = item
    return sorted(selected.values(), key=lambda item: parse_fixture_datetime(item) or start)


def filter_final_results(items: list[dict[str, Any]], day: date) -> list[dict[str, Any]]:
    selected: dict[str, dict[str, Any]] = {}
    for item in items:
        if not is_selected_fixture(item):
            continue
        fixture = item.get("fixture") or {}
        status = str((fixture.get("status") or {}).get("short") or "").upper()
        if status not in FINAL_STATUSES:
            continue
        kickoff = parse_fixture_datetime(item)
        if kickoff is None or kickoff.date() != day:
            continue
        fixture_id = str(fixture.get("id") or "")
        if fixture_id:
            selected[fixture_id] = item
    return sorted(selected.values(), key=lambda item: parse_fixture_datetime(item) or datetime.min.replace(tzinfo=IRAN_TIMEZONE))
