"""Build the ref (seed) tables and the clean layer from raw.

Both are fully rebuilt from version-controlled inputs (raw table + seed CSVs) in
one transaction, so a rerun gives the same result and a failure leaves the
previous build in place.
"""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb

from pula import config, db

log = logging.getLogger(__name__)

SEEDS_DIR = config.SQL_DIR / "seeds"
REF_TABLES = ("season", "crop")


def load_seeds(con: duckdb.DuckDBPyConnection, seeds_dir: Path = SEEDS_DIR) -> dict[str, int]:
    counts = {}
    for name in REF_TABLES:
        db.run_sql_file(con, config.SQL_DIR / "ref" / f"{name}.sql", seed=seeds_dir / f"{name}.csv")
        counts[name] = con.execute(f"SELECT count(*) FROM ref.{name}").fetchone()[0]
    return counts


def build_clean(con: duckdb.DuckDBPyConnection, seeds_dir: Path = SEEDS_DIR) -> int:
    con.begin()
    try:
        counts = load_seeds(con, seeds_dir)
        db.run_sql_file(con, config.SQL_DIR / "clean" / "crop_production.sql")
        rows = con.execute("SELECT count(*) FROM clean.crop_production").fetchone()[0]
        raw_rows = con.execute("SELECT count(*) FROM raw.crop_production").fetchone()[0]
        if rows != raw_rows:  # the clean layer must not drop or duplicate rows
            raise RuntimeError(f"clean.crop_production has {rows} rows; raw has {raw_rows}")
        con.commit()
    except Exception:
        con.rollback()
        raise

    unknown = con.execute(
        "SELECT count(*) FILTER (NOT season_known), count(*) FILTER (NOT crop_known) FROM clean.crop_production"
    ).fetchone()
    log.info("Loaded seeds %s; built clean.crop_production with %d rows", counts, rows)
    if any(unknown):
        log.warning("Rows with season / crop not in seeds: %d / %d", *unknown)
    return rows
