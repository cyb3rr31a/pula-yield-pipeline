from __future__ import annotations

from pula.clean import build_clean
from pula.dq import load_checks, run_checks
from pula.ingest import load_raw_crop
from pula.mart import build_mart
from pula.report import build_dq_report, write_dq_report


def _build(con, csv_path):
    load_raw_crop(con, csv_path)
    build_clean(con)
    run_checks(con)
    build_mart(con)


def test_report_lists_every_check_with_rule_and_decision(con, sample_csv):
    _build(con, sample_csv)
    report = build_dq_report(con)
    for check in load_checks():
        assert f"`{check.id}`" in report
        assert check.rule in report
    assert "## Effect on the yield series" in report
    assert "Examples:" in report


def test_report_ends_with_the_three_issues(con, sample_csv):
    _build(con, sample_csv)
    report = build_dq_report(con)
    headings = [line for line in report.splitlines() if line.startswith("## ")]
    assert headings[-1].startswith("## The three issues")
    for n in ("**1.", "**2.", "**3."):
        assert n in report.split(headings[-1])[1]


def test_report_is_written_to_given_path(con, sample_csv, tmp_path):
    _build(con, sample_csv)
    path = write_dq_report(con, tmp_path / "out" / "dq_report.md")
    assert path.read_text(encoding="utf-8").startswith("# Data quality report")
