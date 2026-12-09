import json

import pytest

from src import report_state


def test_report_is_recorded_and_detected(tmp_path, monkeypatch):
    results_file = tmp_path / "results.json"
    fixtures_file = tmp_path / "fixtures.json"
    monkeypatch.setattr(
        report_state,
        "STATE_FILES",
        {"results": results_file, "fixtures": fixtures_file},
    )

    assert not report_state.report_was_sent("results", "2026-12-09")

    report_state.mark_report_sent(
        "results",
        "2026-12-09",
        image_count=3,
    )

    assert report_state.report_was_sent("results", "2026-12-09")
    saved = json.loads(results_file.read_text(encoding="utf-8"))
    assert saved["sent_reports"]["2026-12-09"]["image_count"] == 3
    assert not report_state.report_was_sent("results", "2026-12-08")
    assert not report_state.report_was_sent("fixtures", "2026-12-09")


def test_corrupt_state_fails_closed(tmp_path, monkeypatch):
    results_file = tmp_path / "results.json"
    results_file.write_text("{broken", encoding="utf-8")
    monkeypatch.setattr(
        report_state,
        "STATE_FILES",
        {"results": results_file, "fixtures": tmp_path / "fixtures.json"},
    )

    with pytest.raises(RuntimeError, match="Cannot read sent-report state"):
        report_state.report_was_sent("results", "2026-12-09")
