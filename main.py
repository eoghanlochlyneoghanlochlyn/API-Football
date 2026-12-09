from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path

from src.api_client import ApiFootballClient
from src.config import IRAN_TIMEZONE
from src.renderer import render_report
from src.report_state import (
    mark_report_pages_sent,
    report_image_count,
    report_sent_pages,
    report_was_sent,
)
from src.selector import filter_final_results, filter_fixtures_window, fixtures_window
from src.telegram import send_images


def _parse_report_date(value: str | None, kind: str) -> date:
    if value:
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise SystemExit(f"Invalid --date '{value}'. Expected YYYY-MM-DD.") from exc
    today = datetime.now(IRAN_TIMEZONE).date()
    return today if kind == "fixtures" else today - timedelta(days=1)


def run_report(kind: str, report_date: date, send_to_telegram: bool) -> list[Path]:
    report_date_key = report_date.isoformat()
    if send_to_telegram and report_was_sent(kind, report_date_key):
        print(
            f"[REPORT] {kind} report for {report_date_key} was already sent; "
            "skipping duplicate delivery."
        )
        return []

    client = ApiFootballClient()

    if kind == "fixtures":
        start, end = fixtures_window(report_date)
        # The 09:00-to-09:00 window can cross midnight, so request both local
        # dates once and filter the exact interval locally.
        raw: list[dict] = []
        for requested_day in sorted({start.date(), (end - timedelta(seconds=1)).date()}):
            raw.extend(client.fetch_fixtures(requested_day.isoformat()))
        matches = filter_fixtures_window(raw, report_date)
        print(
            f"[FIXTURES] Window {start.isoformat()} -> {end.isoformat()}; "
            f"selected {len(matches)} matches."
        )
    elif kind == "results":
        raw = client.fetch_fixtures(report_date.isoformat())
        matches = filter_final_results(raw, report_date)
        print(f"[RESULTS] {report_date.isoformat()}: selected {len(matches)} final matches.")
    else:
        raise ValueError(f"Unknown report kind: {kind}")

    if not matches:
        print(f"[REPORT] No qualifying {kind} matches for {report_date.isoformat()}; nothing will be sent.")
        return []

    output_paths = render_report(matches, kind=kind, report_date=report_date)
    if send_to_telegram:
        caption = (
            "📅 برنامه ی مسابقات امروز \n\n🧠⚽️ @Hooshball"
            if kind == "fixtures"
            else "⚽ نتایج مسابقات روز گذشته\n\n 🧠⚽️ @Hooshball"
        )
        previous_image_count = report_image_count(kind, report_date_key)
        if previous_image_count is not None and previous_image_count != len(output_paths):
            raise RuntimeError(
                f"The number of poster pages for {kind} {report_date_key} changed "
                f"from {previous_image_count} to {len(output_paths)} after a partial send. "
                "Review the state file before retrying to avoid duplicate or mixed reports."
            )

        sent_pages = report_sent_pages(kind, report_date_key)
        pending_paths = [
            path
            for page_number, path in enumerate(output_paths, start=1)
            if page_number not in sent_pages
        ]
        if not pending_paths:
            print(f"[REPORT] All pages for {kind} {report_date_key} are already sent.")
            return output_paths

        page_numbers = {path: index for index, path in enumerate(output_paths, start=1)}

        def record_sent_pages(sent_paths: list[Path] | tuple[Path, ...]) -> None:
            mark_report_pages_sent(
                kind,
                report_date_key,
                page_numbers=[page_numbers[path] for path in sent_paths],
                image_count=len(output_paths),
            )

        if sent_pages:
            print(
                f"[REPORT] Resuming {kind} {report_date_key}; "
                f"already sent pages: {sorted(sent_pages)}."
            )
        send_images(pending_paths, caption, on_images_sent=record_sent_pages)
        print(f"[REPORT] Recorded successful {kind} page delivery for {report_date_key}.")
    return output_paths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Daily API-Football reports for Telegram.")
    parser.add_argument("report", choices=("fixtures", "results"), help="Report type to create.")
    parser.add_argument("--date", help="Base date in YYYY-MM-DD format (Iran local date).")
    parser.add_argument(
        "--send-telegram",
        action="store_true",
        help="Send generated report image(s) to TELEGRAM_CHAT_ID.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    report_date = _parse_report_date(args.date, args.report)
    run_report(args.report, report_date, args.send_telegram)


if __name__ == "__main__":
    main()
