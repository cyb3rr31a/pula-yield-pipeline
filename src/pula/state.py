"""Which pipeline layers are current.

Each stateful step records itself in meta.step_state when it finishes. When a
step runs again, every step after it is marked stale (its row is deleted),
because it was built from inputs that no longer exist. A step refuses to run
unless the step before it is current, and the report only shows sections whose
layer is current.

Without this, `--steps dq` after a full run would leave the mart and geo tables
built from the previous DQ results, and a report would mix the two.
"""

from __future__ import annotations

import duckdb

# Order matters: a step depends on the one before it.
PIPELINE = ("ingest", "clean", "dq", "mart", "geo")
REQUIRES = {"clean": "ingest", "dq": "clean", "mart": "dq", "geo": "mart"}


class PreconditionError(RuntimeError):
    """A step was asked to run on inputs that are missing or stale."""


def _ensure(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS meta")
    con.execute(
        "CREATE TABLE IF NOT EXISTS meta.step_state (step VARCHAR PRIMARY KEY, completed_at TIMESTAMP NOT NULL)"
    )


def mark_done(con: duckdb.DuckDBPyConnection, step: str, changed: bool = True) -> None:
    """Record that `step` finished. If its output changed, everything downstream is now stale."""
    _ensure(con)
    if not changed and is_current(con, step):
        return
    con.execute("INSERT OR REPLACE INTO meta.step_state VALUES (?, current_timestamp)", [step])
    if changed:
        downstream = list(PIPELINE[PIPELINE.index(step) + 1:])
        if downstream:
            con.execute(f"DELETE FROM meta.step_state WHERE step IN ({', '.join('?' * len(downstream))})", downstream)


def is_current(con: duckdb.DuckDBPyConnection, step: str) -> bool:
    _ensure(con)
    return con.execute("SELECT count(*) FROM meta.step_state WHERE step = ?", [step]).fetchone()[0] > 0


def require(con: duckdb.DuckDBPyConnection, step: str) -> None:
    needed = REQUIRES.get(step)
    if needed and not is_current(con, needed):
        raise PreconditionError(
            f"Cannot run '{step}': '{needed}' is missing or out of date (an earlier step was re-run after it). "
            f"Run the pipeline from '{needed}' onwards, e.g. --steps {','.join(PIPELINE[PIPELINE.index(needed):])},report"
        )
