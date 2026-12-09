from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


STATE_DIR = Path("state")
STATE_FILES = {
    "results": STATE_DIR / "results.json",
    "fixtures": STATE_DIR / "fixtures.json",
}


def _state_path(kind: str) -> Path:
    try:
        return STATE_FILES[kind]
    except KeyError as exc:
        raise ValueError(f"Unsupported report kind: {kind}") from exc


def _load_state(kind: str) -> dict[str, Any]:
    path = _state_path(kind)
    if not path.exists():
        return {"sent_reports": {}}

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        # Fail closed: a damaged state file must never silently allow duplicates.
        raise RuntimeError(f"Cannot read sent-report state file {path}: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("sent_reports"), dict):
        raise RuntimeError(f"Invalid sent-report state format in {path}")
    return data


def report_was_sent(kind: str, report_date: str) -> bool:
    """Return whether this report date has already been delivered successfully."""
    return report_date in _load_state(kind)["sent_reports"]


def mark_report_sent(
    kind: str,
    report_date: str,
    *,
    image_count: int,
) -> None:
    """Persist a report only after Telegram confirms the complete send operation."""
    path = _state_path(kind)
    state = _load_state(kind)
    state["sent_reports"][report_date] = {
        "sent_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "image_count": image_count,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
    temporary_path.replace(path)
