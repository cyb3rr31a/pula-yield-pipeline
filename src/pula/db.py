"""DuckDB connection helpers."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import duckdb

from pula import config

SCHEMAS = ("raw", "clean", "mart", "dq")


@contextmanager
def connect(db_path: Path | str | None = None) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open the pipeline database and make sure the layer schemas exist."""
    path = Path(db_path) if db_path is not None else config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    try:
        for schema in SCHEMAS:
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        yield con
    finally:
        con.close()
