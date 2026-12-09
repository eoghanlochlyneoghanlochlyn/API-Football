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


def report_sent_pages(kind: str, report_date: str) -> set[int]:
    """Return one-based poster page numbers already confirmed by Telegram."""
    record = _load_state(kind)["sent_reports"].get(report_date, {})
    if not isinstance(record, dict):
        raise RuntimeError(f"Invalid report entry for {kind} {report_date}")
    pages = record.get("sent_pages", [])
    if not isinstance(pages, list) or any(
        not isinstance(page, int) or page < 1 for page in pages
    ):
        raise RuntimeError(f"Invalid sent page list for {kind} {report_date}")
    return set(pages)


def report_image_count(kind: str, report_date: str) -> int | None:
    """Return the expected number of pages from a previous partial send."""
    record = _load_state(kind)["sent_reports"].get(report_date, {})
    if not isinstance(record, dict):
        raise RuntimeError(f"Invalid report entry for {kind} {report_date}")
    count = record.get("image_count")
    if count is None:
        return None
    if not isinstance(count, int) or count < 1:
        raise RuntimeError(f"Invalid image count for {kind} {report_date}")
    return count


def report_was_sent(kind: str, report_date: str) -> bool:
    """Return whether every poster page for this report date was delivered."""
    image_count = report_image_count(kind, report_date)
    return (
        image_count is not None
        and len(report_sent_pages(kind, report_date)) >= image_count
    )


def mark_report_pages_sent(
    kind: str,
    report_date: str,
    *,
    page_numbers: list[int],
    image_count: int,
) -> None:
    """Persist confirmed page deliveries, including partial multi-poster sends."""
    if image_count < 1 or any(page < 1 or page > image_count for page in page_numbers):
        raise ValueError("Invalid report page number or image count")

    path = _state_path(kind)
    state = _load_state(kind)
    record = state["sent_reports"].setdefault(report_date, {})
    if not isinstance(record, dict):
        raise RuntimeError(f"Invalid report entry for {kind} {report_date}")

    previous_count = record.get("image_count")
    if previous_count not in (None, image_count):
        raise RuntimeError(
            f"Poster count changed during a partial send for {kind} {report_date}; "
            "review the state file before retrying."
        )

    pages = set(record.get("sent_pages", []))
    pages.update(page_numbers)
    record.update(
        {
            "sent_pages": sorted(pages),
            "image_count": image_count,
            "sent_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(path)
