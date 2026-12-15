"""Load the crop CSV unchanged into the raw layer.

Idempotency: the file's SHA-256 is stored in raw._load_log. If the same file is
loaded again, the step is a no-op. A different file replaces the raw table in a
single transaction, so a failed load never leaves a half-written table.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

import duckdb

from pula import config

log = logging.getLogger(__name__)

RAW_SQL = config.SQL_DIR / "raw" / "crop_production.sql"


class SchemaError(ValueError):
    """The delivered file does not have the columns we expect."""


@dataclass(frozen=True)
class LoadResult:
    status: str  # "loaded" or "skipped"
    rows: int
    sha256: str


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ensure_load_log(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS raw._load_log (
            table_name   VARCHAR   NOT NULL,
            source_file  VARCHAR   NOT NULL,
            sha256       VARCHAR   NOT NULL,
            row_count    BIGINT    NOT NULL,
            loaded_at    TIMESTAMP NOT NULL
        )
        """
    )


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    return (
        con.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
            [schema, table],
        ).fetchone()[0]
        > 0
    )


def load_raw_crop(con: duckdb.DuckDBPyConnection, csv_path: Path | None = None) -> LoadResult:
    csv_path = Path(csv_path or config.CROP_CSV)
    if not csv_path.exists():
        raise FileNotFoundError(f"{csv_path} not found. Run the fetch step first.")

    sha = file_sha256(csv_path)
    _ensure_load_log(con)
    last = con.execute(
        "SELECT sha256, row_count FROM raw._load_log WHERE table_name = 'crop_production' "
        "ORDER BY loaded_at DESC LIMIT 1"
    ).fetchone()
    if last and last[0] == sha and _table_exists(con, "raw", "crop_production"):
        log.info("raw.crop_production is up to date (sha256 %s..., %d rows); skipping", sha[:12], last[1])
        return LoadResult("skipped", last[1], sha)

    con.begin()
    try:
        # read_csv takes a literal path; escape quotes rather than trusting the file name.
        path_literal = str(csv_path).replace("'", "''")
        con.execute(
            f"""
            CREATE OR REPLACE TEMP TABLE _stage_crop_production AS
            SELECT * FROM read_csv('{path_literal}', header = true, delim = ',', all_varchar = true)
            """
        )
        columns = [row[0] for row in con.execute("DESCRIBE _stage_crop_production").fetchall()]
        if columns != config.CROP_COLUMNS:
            raise SchemaError(f"Unexpected columns in {csv_path.name}: {columns}; expected {config.CROP_COLUMNS}")

        con.execute(RAW_SQL.read_text(), {"source_file": csv_path.name, "sha256": sha})
        rows = con.execute("SELECT count(*) FROM raw.crop_production").fetchone()[0]
        con.execute(
            "INSERT INTO raw._load_log VALUES ('crop_production', ?, ?, ?, current_timestamp)",
            [csv_path.name, sha, rows],
        )
        con.execute("DROP TABLE _stage_crop_production")
        con.commit()
    except Exception:
        con.rollback()
        raise

    if rows != config.EXPECTED_CROP_ROWS:
        log.warning("Loaded %d rows; the brief states %d", rows, config.EXPECTED_CROP_ROWS)
    log.info("Loaded %d rows into raw.crop_production (sha256 %s...)", rows, sha[:12])
    return LoadResult("loaded", rows, sha)
