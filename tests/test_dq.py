from __future__ import annotations

import pytest
from typer.testing import CliRunner

from pula import cli, config
from pula.clean import build_clean
from pula.dq import DQBlockingError, load_checks, parse_check, run_checks
from pula.ingest import load_raw_crop


def _build(con, csv_path, extra_rows: str = ""):
    if extra_rows:
        with csv_path.open("a", newline="") as fh:
            fh.write(extra_rows)
    load_raw_crop(con, csv_path)
    build_clean(con)


def _results(con) -> dict[str, int]:
    return dict(con.execute("SELECT check_id, failing_rows FROM dq.check_results").fetchall())


def _flagged(con, check_id) -> list[int]:
    return [r[0] for r in con.execute(
        "SELECT _row_id FROM dq.row_flags WHERE check_id = ? ORDER BY _row_id", [check_id]
    ).fetchall()]


def test_fixture_passes_blocking_checks_and_warns_on_missing_production(con, sample_csv):
    _build(con, sample_csv)
    results = run_checks(con)

    by_id = {r.check.id: r for r in results}
    assert all(r.passed for r in results if r.check.severity == "block")
    assert by_id["production_present"].failing_rows == 1
    assert _flagged(con, "production_present") == [3]
    assert by_id["production_present"].examples[0]["district_name"] == "ANANTAPUR"


@pytest.mark.parametrize(
    "bad_row, check_id, expected_rows",
    [
        ("Bihar,,2005,Kharif,Maize,10,20\n", "key_columns_present", [6]),
        ("Bihar,ARARIA,20O5,Kharif,Maize,10,20\n", "key_columns_present", [6]),
        # Same key as row 1 once trimmed and upper-cased: both rows are reported.
        ("andaman and nicobar islands ,Nicobars,2000,KHARIF,arecanut,1,1\n", "natural_key_unique", [1, 6]),
        ("Bihar,ARARIA,2030,Kharif,Maize,10,20\n", "year_and_season_valid", [6]),
        ("Bihar,ARARIA,2005,Monsoon,Maize,10,20\n", "year_and_season_valid", [6]),
    ],
)
def test_blocking_checks_catch_bad_rows(con, sample_csv, bad_row, check_id, expected_rows):
    _build(con, sample_csv, bad_row)

    with pytest.raises(DQBlockingError, match=check_id):
        run_checks(con)
    # Results are committed even though the run is blocked, so the report can explain why.
    assert _results(con)[check_id] == len(expected_rows)
    assert _flagged(con, check_id) == expected_rows


def test_rerun_replaces_results(con, sample_csv):
    _build(con, sample_csv)
    run_checks(con)
    first = con.execute("SELECT * FROM dq.check_results ORDER BY check_order").fetchall()
    flags = con.execute("SELECT * FROM dq.row_flags ORDER BY ALL").fetchall()
    run_checks(con)
    assert con.execute("SELECT * FROM dq.check_results ORDER BY check_order").fetchall() == first
    assert con.execute("SELECT * FROM dq.row_flags ORDER BY ALL").fetchall() == flags


def test_all_shipped_checks_parse():
    checks = load_checks()
    assert len(checks) >= 4
    assert {c.severity for c in checks} <= {"block", "warn"}


def test_header_validation(tmp_path):
    bad = tmp_path / "bad.sql"
    bad.write_text("-- id: x\n-- severity: maybe\nSELECT 1 AS _row_id\n")
    with pytest.raises(ValueError, match="missing header fields"):
        parse_check(bad)

    bad.write_text(
        "-- id: x\n-- dimension: d\n-- severity: maybe\n-- action: flag\n-- rule: r\n-- rationale: r\n"
        "SELECT 1 AS _row_id\n"
    )
    with pytest.raises(ValueError, match="severity"):
        parse_check(bad)


def test_check_must_return_row_id(con, sample_csv, tmp_path):
    _build(con, sample_csv)
    (tmp_path / "01.sql").write_text(
        "-- id: x\n-- dimension: d\n-- severity: warn\n-- action: flag\n-- rule: r\n-- rationale: r\n"
        "SELECT state_name FROM clean.crop_production\n"
    )
    with pytest.raises(ValueError, match="_row_id"):
        run_checks(con, sql_dir=tmp_path)


def test_cli_exits_3_when_a_blocking_check_fails(monkeypatch, tmp_path, sample_csv):
    with sample_csv.open("a", newline="") as fh:
        fh.write("Bihar,ARARIA,2030,Kharif,Maize,10,20\n")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "cli.duckdb")
    monkeypatch.setattr(config, "CROP_CSV", sample_csv)
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")

    result = CliRunner().invoke(cli.app, ["run", "--steps", "ingest,clean,dq"])
    assert result.exit_code == cli.EXIT_DQ_BLOCKED
    # The report is still written, and says why the load stopped.
    report = (tmp_path / "reports" / "dq_report.md").read_text(encoding="utf-8")
    assert "The load was blocked" in report and "year_and_season_valid" in report


def test_cli_exits_0_on_clean_fixture(monkeypatch, tmp_path, sample_csv):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "cli.duckdb")
    monkeypatch.setattr(config, "CROP_CSV", sample_csv)
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")

    result = CliRunner().invoke(cli.app, ["run", "--steps", "ingest,clean,dq"])
    assert result.exit_code == 0, result.output
