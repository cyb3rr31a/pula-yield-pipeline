"""Running steps out of order must not mix layers built from different inputs."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from pula import cli, config, db, state


@pytest.fixture
def run(monkeypatch, tmp_path, sample_csv):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "state.duckdb")
    monkeypatch.setattr(config, "CROP_CSV", sample_csv)
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")

    def _run(steps: str) -> int:
        return CliRunner().invoke(cli.app, ["run", "--steps", steps]).exit_code

    return _run


def _current(tmp_path) -> set[str]:
    with db.connect(tmp_path / "state.duckdb") as con:
        return {s for s in state.PIPELINE if state.is_current(con, s)}


def test_rerunning_a_step_makes_later_steps_stale(run, tmp_path):
    assert run("ingest,clean,dq,mart") == 0
    assert _current(tmp_path) == {"ingest", "clean", "dq", "mart"}

    assert run("dq") == 0
    assert _current(tmp_path) == {"ingest", "clean", "dq"}


def test_step_on_stale_input_is_refused(run, tmp_path):
    assert run("ingest,clean,dq,mart") == 0
    assert run("clean") == 0  # dq and mart are now stale
    assert run("mart") == cli.EXIT_PRECONDITION
    assert run("geo") == cli.EXIT_PRECONDITION  # refused before the boundary files are even read


def test_unchanged_ingest_does_not_invalidate_downstream(run, tmp_path):
    assert run("ingest,clean,dq,mart") == 0
    assert run("ingest") == 0  # same file: skipped
    assert _current(tmp_path) == {"ingest", "clean", "dq", "mart"}


def test_report_after_dq_rerun_leaves_out_stale_mart_sections(run, tmp_path):
    assert run("ingest,clean,dq,mart,report") == 0
    full = (tmp_path / "reports" / "dq_report.md").read_text(encoding="utf-8")
    assert "## Effect on the yield series" in full

    assert run("dq,report") == 0
    partial = (tmp_path / "reports" / "dq_report.md").read_text(encoding="utf-8")
    assert "## Effect on the yield series" not in partial


def test_report_without_dq_is_refused(run):
    assert run("ingest,clean") == 0
    assert run("report") == cli.EXIT_PRECONDITION
