from __future__ import annotations

from typing import Any

from src.config import PERSIAN_LEAGUE_NAMES

_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def persian_digits(value: Any) -> str:
    return str(value).translate(_DIGITS)


def competition_title(league: dict[str, Any]) -> str:
    name = str(league.get("name") or "رقابت نامشخص")
    return PERSIAN_LEAGUE_NAMES.get(name, name)


def kickoff_label(item: dict[str, Any]) -> str:
    fixture = item.get("fixture") or {}
    status = str((fixture.get("status") or {}).get("short") or "").upper()
    raw_date = fixture.get("date")
    if status == "TBD":
        return "زمان نامشخص"
    if status == "PST":
        return "به تعویق افتاد"
    if not raw_date:
        return "—"
    try:
        from datetime import datetime
        parsed = datetime.fromisoformat(str(raw_date).replace("Z", "+00:00"))
        return persian_digits(parsed.strftime("%H:%M"))
    except ValueError:
        return "—"


def final_score(item: dict[str, Any]) -> tuple[str, str | None]:
    """Return the displayed score and an optional match-end note."""
    fixture = item.get("fixture") or {}
    status = str((fixture.get("status") or {}).get("short") or "").upper()
    goals = item.get("goals") or {}
    score = item.get("score") or {}

    def pair(value: Any) -> tuple[int, int] | None:
        if not isinstance(value, dict):
            return None
        home, away = value.get("home"), value.get("away")
        if isinstance(home, int) and isinstance(away, int):
            return home, away
        return None

    if status == "WO" and goals.get("home") is None:
        return "حذف انضباطی", None
    if status == "AWD" and goals.get("home") is None:
        return "نتیجه انضباطی", None

    normal = pair(score.get("fulltime")) or pair(goals)
    extra = pair(score.get("extratime"))
    penalties = pair(score.get("penalty"))

    if status == "PEN":
        displayed = extra or normal
        if displayed is None:
            return "نتیجه ثبت نشده", "پنالتی"
        main = f"{displayed[0]} - {displayed[1]}"
        note = f"پنالتی {penalties[0]} - {penalties[1]}" if penalties else "پایان با پنالتی"
        return persian_digits(main), persian_digits(note)

    if status == "AET":
        displayed = extra or pair(goals) or normal
        if displayed is None:
            return "نتیجه ثبت نشده", "وقت اضافه"
        return persian_digits(f"{displayed[0]} - {displayed[1]}"), "وقت اضافه"

    if normal is None:
        return "نتیجه ثبت نشده", None
    note = "نتیجه انضباطی" if status == "AWD" else ("برد انضباطی" if status == "WO" else None)
    return persian_digits(f"{normal[0]} - {normal[1]}"), note
