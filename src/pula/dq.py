"""Data quality checks.

Each check is a SQL file in sql/dq/ with a metadata header and a SELECT that
returns the failing rows (it must include `_row_id`). The runner:

  * records rule, severity, action, failing-row count and 5 example rows in
    dq.check_results;
  * records every failing (check_id, _row_id) pair in dq.row_flags, which later
    layers use to flag or exclude rows;
  * raises DQBlockingError after all checks have run if any `block` check
    failed. Results are committed first, so the report can explain the stop.

Both tables are rebuilt on every run, so they always describe the current data.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import duckdb

from pula import config

log = logging.getLogger(__name__)

DQ_SQL_DIR = config.SQL_DIR / "dq"
SEVERITIES = {"block", "warn"}
ACTIONS = {"fix", "flag", "exclude"}
REQUIRED_FIELDS = ("id", "dimension", "severity", "action", "rule", "rationale")
EXAMPLE_ROWS = 5

_HEADER = re.compile(r"^--\s*(\w+):\s*(.+?)\s*$")


class DQBlockingError(RuntimeError):
    """One or more blocking checks failed; downstream layers must not be built."""


@dataclass(frozen=True)
class Check:
    id: str
    dimension: str
    severity: str
    action: str
    rule: str
    rationale: str
    sql: str
    path: Path


@dataclass(frozen=True)
class CheckResult:
    check: Check
    failing_rows: int
    examples: list[dict]

    @property
    def passed(self) -> bool:
        return self.failing_rows == 0


def parse_check(path: Path) -> Check:
    text = path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    body: list[str] = []
    for line in text.splitlines():
        m = _HEADER.match(line)
        if m and not body:
            meta[m.group(1)] = m.group(2)
        elif line.strip() or body:
            body.append(line)

    missing = [f for f in REQUIRED_FIELDS if f not in meta]
    if missing:
        raise ValueError(f"{path.name}: missing header fields {missing}")
    if meta["severity"] not in SEVERITIES:
        raise ValueError(f"{path.name}: severity must be one of {sorted(SEVERITIES)}")
    if meta["action"] not in ACTIONS:
        raise ValueError(f"{path.name}: action must be one of {sorted(ACTIONS)}")
    sql = "\n".join(body).strip().rstrip(";")
    return Check(sql=sql, path=path, **{f: meta[f] for f in REQUIRED_FIELDS})


def load_checks(sql_dir: Path = DQ_SQL_DIR) -> list[Check]:
    checks = [parse_check(p) for p in sorted(sql_dir.glob("*.sql"))]
    ids = [c.id for c in checks]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate check ids in {sql_dir}: {ids}")
    return checks


def _create_tables(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE dq.check_results (
            check_order   INTEGER PRIMARY KEY,
            check_id      VARCHAR NOT NULL UNIQUE,
            dimension     VARCHAR NOT NULL,
            severity      VARCHAR NOT NULL,
            action        VARCHAR NOT NULL,
            rule          VARCHAR NOT NULL,
            rationale     VARCHAR NOT NULL,
            failing_rows  BIGINT  NOT NULL,
            passed        BOOLEAN NOT NULL,
            examples_json VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE dq.row_flags (
            check_id  VARCHAR NOT NULL,
            _row_id   BIGINT  NOT NULL,
            severity  VARCHAR NOT NULL,
            action    VARCHAR NOT NULL,
            PRIMARY KEY (check_id, _row_id)
        )
        """
    )


def run_check(con: duckdb.DuckDBPyConnection, check: Check) -> CheckResult:
    con.execute(f"CREATE OR REPLACE TEMP VIEW _dq_failures AS {check.sql}")
    columns = [r[0] for r in con.execute("DESCRIBE _dq_failures").fetchall()]
    if "_row_id" not in columns:
        raise ValueError(f"{check.path.name}: the query must return a _row_id column")

    failing = con.execute("SELECT count(DISTINCT _row_id) FROM _dq_failures").fetchone()[0]
    examples = (
        con.execute(f"SELECT * FROM _dq_failures ORDER BY _row_id LIMIT {EXAMPLE_ROWS}")
        .df()
        .astype(object)
        .where(lambda df: df.notna(), None)
        .to_dict(orient="records")
    )
    con.execute(
        "INSERT INTO dq.row_flags SELECT DISTINCT ?, _row_id, ?, ? FROM _dq_failures",
        [check.id, check.severity, check.action],
    )
    return CheckResult(check, failing, examples)


def run_checks(con: duckdb.DuckDBPyConnection, sql_dir: Path = DQ_SQL_DIR) -> list[CheckResult]:
    checks = load_checks(sql_dir)
    con.begin()
    try:
        _create_tables(con)
        results = []
        for order, check in enumerate(checks, start=1):
            result = run_check(con, check)
            con.execute(
                "INSERT INTO dq.check_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [order, check.id, check.dimension, check.severity, check.action, check.rule,
                 check.rationale, result.failing_rows, result.passed,
                 json.dumps(result.examples, default=str)],
            )
            results.append(result)
        con.execute("DROP VIEW IF EXISTS _dq_failures")
        con.commit()
    except Exception:
        con.rollback()
        raise

    for r in results:
        status = "PASS" if r.passed else ("FAIL" if r.check.severity == "block" else "WARN")
        log.info("DQ %-4s %-28s %s/%s  %8d rows", status, r.check.id, r.check.severity, r.check.action, r.failing_rows)

    blocking = [r for r in results if r.check.severity == "block" and not r.passed]
    if blocking:
        detail = ", ".join(f"{r.check.id} ({r.failing_rows} rows)" for r in blocking)
        raise DQBlockingError(f"Blocking data quality checks failed: {detail}. See dq.check_results.")
    return results
