"""Small helpers for writing markdown reports."""

from __future__ import annotations

import pandas as pd


def md_table(df: pd.DataFrame, max_rows: int | None = None) -> str:
    """Render a DataFrame as a GitHub markdown table.

    Integers get thousands separators except in year columns (names ending in
    'year', e.g. crop_year); floats get 3 decimals below 1,000 and none above.
    """
    if df.empty:
        return "_(none)_\n"
    shown = df if max_rows is None else df.head(max_rows)

    def fmt(v: object, col: str) -> str:
        if v is None or v is pd.NA or (isinstance(v, float) and pd.isna(v)):
            return ""
        if hasattr(v, "item"):  # numpy scalar -> Python scalar
            v = v.item()
        if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
            v = int(v)
        if isinstance(v, bool):
            return str(v).lower()
        if isinstance(v, int):
            return str(v) if col.endswith("year") else f"{v:,}"
        if isinstance(v, float):
            return f"{v:,.3f}" if abs(v) < 1000 else f"{v:,.0f}"
        return str(v).replace("|", "\\|").replace("\n", " ")

    cols = [str(c) for c in shown.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += [
        "| " + " | ".join(fmt(v, c) for v, c in zip(row, cols)) + " |"
        for row in shown.itertuples(index=False)
    ]
    if max_rows is not None and len(df) > max_rows:
        lines.append(f"\n_{len(df) - max_rows:,} more rows not shown._")
    return "\n".join(lines) + "\n"
