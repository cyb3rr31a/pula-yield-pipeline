"""Build the mart (gold) layer: lookup tables, the fact table and the yield view.

Rebuilt from clean + dq in one transaction. Tables are dropped in reverse
dependency order first because the fact table has foreign keys to the lookups.
"""

from __future__ import annotations

import logging

import duckdb

from pula import config, db
from pula.state import PreconditionError

log = logging.getLogger(__name__)

MART_SQL_DIR = config.SQL_DIR / "mart"
# Reverse dependency order: dependants first. Everything the geo step derives
# from the mart is dropped too, so it can never outlive the mart it came from;
# the geo step rebuilds it. The geo match tables reference dim_district, so they
# go before it.
DROP_ORDER = (
    ("TABLE", "mart.rice_yield_district"),
    ("TABLE", "mart.district_area_issue"),
    ("TABLE", "mart.state_area_check"),
    ("TABLE", "mart.district_area_check"),
    ("TABLE", "mart.district_geo_failure"),
    ("TABLE", "mart.district_geo_match"),
    ("TABLE", "mart.boundary_district"),
    ("VIEW", "mart.v_yield_series"),
    ("TABLE", "mart.fact_crop_production"),
    ("TABLE", "mart.dim_district"),
    ("TABLE", "mart.dim_state"),
    ("TABLE", "mart.dim_crop"),
    ("TABLE", "mart.dim_season"),
)


class MartPreconditionError(PreconditionError):
    """The mart cannot be built from the current clean/dq state."""


def _check_preconditions(con: duckdb.DuckDBPyConnection) -> None:
    has_results = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'dq' AND table_name = 'check_results'"
    ).fetchone()[0]
    if not has_results:
        raise MartPreconditionError("No DQ results found. Run the dq step before mart.")
    blocked = con.execute(
        "SELECT string_agg(check_id, ', ') FROM dq.check_results WHERE severity = 'block' AND NOT passed"
    ).fetchone()[0]
    if blocked:
        raise MartPreconditionError(f"Blocking DQ checks failed ({blocked}); the mart was not rebuilt.")


def build_mart(con: duckdb.DuckDBPyConnection) -> dict[str, int]:
    _check_preconditions(con)
    con.begin()
    try:
        for kind, name in DROP_ORDER:
            con.execute(f"DROP {kind} IF EXISTS {name}")
        for path in sorted(MART_SQL_DIR.glob("*.sql")):
            db.run_sql_file(con, path)

        clean_rows = con.execute("SELECT count(*) FROM clean.crop_production").fetchone()[0]
        fact_rows = con.execute("SELECT count(*) FROM mart.fact_crop_production").fetchone()[0]
        if fact_rows != clean_rows:  # an inner join must never drop rows silently
            raise RuntimeError(f"fact_crop_production has {fact_rows} rows; clean has {clean_rows}")
        con.commit()
    except Exception:
        con.rollback()
        raise

    counts = dict(
        con.execute(
            "SELECT yield_status, count(*) FROM mart.fact_crop_production GROUP BY 1 ORDER BY 2 DESC"
        ).fetchall()
    )
    log.info("Built mart.fact_crop_production: %d rows, yield status %s", fact_rows, counts)
    return counts
