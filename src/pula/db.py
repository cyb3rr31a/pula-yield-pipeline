"""DuckDB connection helpers."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import duckdb

from pula import config

SCHEMAS = ("raw", "ref", "clean", "mart", "dq")
MACROS_SQL = config.SQL_DIR / "macros.sql"


def sql_literal(value: str | Path) -> str:
    """Quote a value as a SQL string literal, for table functions that take a path."""
    return "'" + str(value).replace("\\", "/").replace("'", "''") + "'"


def run_sql_file(con: duckdb.DuckDBPyConnection, path: Path, **params: str | Path) -> None:
    """Execute a SQL file. `{name}` placeholders are replaced with quoted literals."""
    sql = path.read_text(encoding="utf-8")
    for name, value in params.items():
        sql = sql.replace("{" + name + "}", sql_literal(value))
    con.execute(sql)


@contextmanager
def connect(db_path: Path | str | None = None) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open the pipeline database, make sure the layer schemas exist and register macros."""
    path = Path(db_path) if db_path is not None else config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    try:
        for schema in SCHEMAS:
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        con.execute(MACROS_SQL.read_text(encoding="utf-8"))
        yield con
    finally:
        con.close()
