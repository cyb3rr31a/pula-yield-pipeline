"""Render reports/dq_report.md from dq.check_results and the mart.

All numbers come from the database at render time, so the written conclusions
stay in step with the data. The report is also written when a blocking check
stops the pipeline, in which case the yield-series sections are omitted.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

from pula import config, state
from pula.markdown import md_table

log = logging.getLogger(__name__)

ACTION_MEANING = {
    "fix": "corrected in the clean layer",
    "flag": "kept in the yield series, listed in `dq_flags`",
    "exclude": "kept in the fact table, left out of the yield series",
}


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    return con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()[0] > 0


def _current(con: duckdb.DuckDBPyConnection, step: str, table: str) -> bool:
    """True if mart.<table> exists and was built from the current inputs.

    When the pipeline is run through the CLI, meta.step_state says whether the
    step is current (a re-run of an earlier step makes it stale). Code that calls
    the build functions directly (tests, notebooks) has no step state, so the
    table's existence is enough.
    """
    if not _table_exists(con, "mart", table):
        return False
    if not _table_exists(con, "meta", "step_state"):
        return True
    return state.is_current(con, step)


def _scalar(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None, default=0):
    row = con.execute(sql, params or []).fetchone()
    return default if row is None or row[0] is None else row[0]


def _failing(results: pd.DataFrame, check_id: str) -> int:
    match = results.loc[results["check_id"] == check_id, "failing_rows"]
    return int(match.iloc[0]) if len(match) else 0


def _pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def _summary(con, results: pd.DataFrame, total: int) -> list[str]:
    s = ["## Summary\n"]
    blocked = results[(results["severity"] == "block") & (~results["passed"])]
    if len(blocked):
        s.append(
            f"**The load was blocked** by {len(blocked)} check(s): "
            + ", ".join(f"`{c}`" for c in blocked["check_id"])
            + ". The mart was not rebuilt.\n"
        )
    elif _current(con, "mart", "fact_crop_production"):
        in_series = _scalar(con, "SELECT count(*) FROM mart.fact_crop_production WHERE in_yield_series")
        s.append(
            f"All blocking checks passed. {total:,} rows were loaded; {in_series:,} ({_pct(in_series, total)}) "
            "are in the yield series used for pricing. No row was deleted: excluded rows stay in "
            "`mart.fact_crop_production` with a `yield_status` explaining why.\n"
        )

    table = results.assign(
        check=results["check_id"].map(lambda c: f"`{c}`"),
        pct_of_rows=results["failing_rows"].map(lambda n: _pct(int(n), total)),
        result=results.apply(
            lambda r: "pass" if r["passed"] else ("**FAIL**" if r["severity"] == "block" else "warn"), axis=1
        ),
    )[["check_order", "check", "dimension", "severity", "action", "failing_rows", "pct_of_rows", "result"]]
    s.append(md_table(table.rename(columns={"check_order": "#"})))
    s.append(
        "\nSeverity: `block` stops the pipeline before the mart is built; `warn` records the problem and continues. "
        "Action: " + "; ".join(f"`{a}` = {m}" for a, m in ACTION_MEANING.items()) + ".\n"
    )
    return s


def _yield_effect(con) -> list[str]:
    if not _current(con, "mart", "fact_crop_production"):
        return []
    df = con.execute(
        """
        SELECT yield_status, count(*) AS rows, count(yield_t_per_ha) AS rows_with_a_yield_value
        FROM mart.fact_crop_production GROUP BY 1 ORDER BY rows DESC
        """
    ).df()
    return [
        "## Effect on the yield series\n",
        "Each fact row gets the first reason that keeps it out of the series (structural reasons first, then "
        "DQ checks with action `exclude`). Rows excluded by a plausibility check keep their computed yield so "
        "it can be inspected.\n",
        md_table(df),
    ]


def _details(results: pd.DataFrame) -> list[str]:
    s = ["## Checks in detail\n"]
    for r in results.itertuples(index=False):
        s.append(f"### {r.check_order}. `{r.check_id}`\n")
        s.append(f"- **Rule:** {r.rule}")
        s.append(f"- **Dimension / severity / action:** {r.dimension} / {r.severity} / {r.action} "
                 f"({ACTION_MEANING[r.action]})")
        s.append(f"- **Failing rows:** {int(r.failing_rows):,}")
        s.append(f"- **Decision and why:** {r.rationale}\n")
        examples = json.loads(r.examples_json)
        if examples:
            s.append("Examples:\n")
            s.append(md_table(pd.DataFrame(examples)))
        s.append("")
    return s


def _not_added() -> list[str]:
    return [
        "## Checks considered and not added\n",
        "- **Near-duplicate district names within a state** (Jaro-Winkler similarity of 0.88 or more). Tested on "
        "this delivery: every pair found was a real pair of districts (East/West Godavari, Medinipur East/West, "
        "24 Paraganas North/South, Etah/Etawah). The check would only add noise. Name problems that matter "
        "surface instead when districts are matched to boundary polygons (Part C).\n"
        "- **Same district name in two states** (6 names, e.g. AURANGABAD in Bihar and Maharashtra). These are "
        "genuinely different districts. The model handles them by keying districts on state + name, so no row "
        "needs a flag.\n",
    ]


def _top_three(con, results: pd.DataFrame, total: int) -> list[str]:
    zero = _failing(results, "zero_production")
    zero_cluster = _scalar(
        con,
        """
        SELECT count(*) FROM clean.crop_production
        WHERE area_ha > 0 AND production = 0
          AND state_key IN ('MADHYA PRADESH', 'TAMIL NADU', 'RAJASTHAN') AND crop_year IN (2002, 2003)
        """,
    )
    always_zero = _scalar(
        con,
        """
        SELECT count(*) FROM (
            SELECT crop_key FROM clean.crop_production GROUP BY crop_key
            HAVING count(*) FILTER (WHERE production > 0) = 0
        )
        """,
    )
    above_max = _failing(results, "yield_below_crop_maximum")
    worst = con.execute(
        """
        SELECT c.crop_name, c.state_name, c.district_name, c.crop_year,
               c.production / c.area_ha AS y, r.max_plausible_t_per_ha
        FROM dq.row_flags AS f
        JOIN clean.crop_production AS c USING (_row_id)
        JOIN ref.crop AS r USING (crop_key)
        WHERE f.check_id = 'yield_below_crop_maximum'
        ORDER BY y / r.max_plausible_t_per_ha DESC
        LIMIT 1
        """
    ).fetchone()
    outliers = _failing(results, "yield_not_outlier_in_series")
    units = _failing(results, "production_in_tonnes")
    coconut = con.execute(
        """
        SELECT min(m), max(m) FROM (
            SELECT state_key, median(production / area_ha) AS m
            FROM clean.crop_production
            WHERE crop_key = 'COCONUT' AND area_ha > 0 AND production > 0
            GROUP BY state_key HAVING count(*) >= 10
        )
        """
    ).fetchone()
    jute = con.execute(
        """
        WITH m AS (
            SELECT state_name, median(production / area_ha) AS m
            FROM clean.crop_production
            WHERE crop_key = 'JUTE' AND area_ha > 0 AND production > 0
            GROUP BY state_name HAVING count(*) >= 10
        )
        SELECT arg_min(state_name, m), min(m), arg_max(state_name, m), max(m) FROM m
        """
    ).fetchone()
    whole_year = _failing(results, "whole_year_not_sum_of_seasons")
    splits = area_years = None
    if _current(con, "geo", "district_area_issue"):
        splits = _scalar(con, "SELECT count(*) FROM mart.district_area_issue WHERE likely_cause = 'split_during_data_period'")
        area_years = _scalar(con, "SELECT count(*) FROM mart.district_area_check WHERE issue IS NOT NULL")

    worst_text = (
        f"The worst is {worst[0]} in {worst[2].title()}, {worst[1]} ({worst[3]}) at {worst[4]:,.0f} t/ha, "
        f"against a bound of {worst[5]:g}. "
        if worst else ""
    )
    coconut_text = (
        f"State medians for coconut range from {coconut[0]:,.1f} to {coconut[1]:,.0f} per hectare, a factor "
        f"of about {coconut[1] / coconut[0]:,.0f}: some states report tonnes and others report nuts. "
        if coconut and coconut[0] else ""
    )

    return [
        "## The three issues that would most distort a yield series for insurance pricing\n",
        "Area-yield index insurance pays when a district's yield falls below a trigger set from its history, "
        "so the premium depends on the mean and, above all, on the frequency and depth of low years. "
        "Errors that create fake low years, or that inflate the historical mean, distort the price most.\n",
        f"**1. Zeros that mean \"not reported\" ({zero:,} rows, {_pct(zero, total)}).** "
        f"A zero production with positive area reads as a 100% crop loss, the most extreme claim year possible. "
        f"The evidence says most are not real losses: {always_zero} crops are zero in every row they appear in, "
        f"and {zero_cluster:,} of the zeros ({_pct(zero_cluster, zero)}) sit in just three states in 2002-03. "
        "Left in, they would add fake "
        "total-loss years, raise the expected payout and overprice the product in exactly those districts. "
        "Handling: the yield is set to NULL and the rows are flagged for partner confirmation, because some "
        "zeros may be genuine failures in the 2002 drought.\n",
        f"**2. Impossible values from data entry or unit slips ({above_max:,} rows above a crop bound).** "
        f"{worst_text}A single such value can multiply a district's long-run mean yield many times over. "
        "That puts every normal year far below the mean, so the trigger fires every year, or it inflates the "
        "variance and the premium with it. Handling: values above a generous agronomic bound are excluded. "
        f"A further {outliers:,} rows are statistical outliers within their own series and are flagged but kept, "
        "because a real disaster year is exactly what the product must price. For example, several Nicobar "
        "Islands crops are extreme outliers in 2005, the year after the December 2004 tsunami; whether those "
        "are real losses or reporting problems needs the partner's answer, not an automatic deletion.\n",
        f"**3. The same crop reported in different units ({units:,} rows outside the t/ha series).** "
        f"{coconut_text}Cotton is published in 170 kg bales and jute and mesta in 180 kg bales, but states did "
        "not apply this consistently"
        + (f": jute's median ranges from {jute[1]:.1f} per hectare in {jute[0]} to {jute[3]:.1f} in {jute[2]}"
           if jute and jute[1] else "")
        + ". Mixing units makes one state look many times more productive than its neighbour, and "
        "it breaks any series that crosses a change in reporting practice. Handling: these crops are labelled "
        "with their unit and kept out of the t/ha series rather than converted on a guess.\n",
        "**Also considered:** 'Whole Year' rows that repeat the sum of the seasons "
        f"({whole_year:,} rows, now excluded). They double any area or production total, but they distort a "
        "yield ratio less, because the duplicate has the same ratio as its seasons. Boundary changes also break "
        "series: "
        + (f"the land-area check (`crop_area_within_land_area`) found {splits} districts split during 1997-2015 "
           f"whose early years cover more land than their later years, and {area_years:,} district-years in total "
           "where crop area exceeds land area. See `reports/geo_report.md`.\n"
           if splits is not None else "see the geospatial matching in Part C.\n"),
    ]


def build_dq_report(con: duckdb.DuckDBPyConnection) -> str:
    results = con.execute("SELECT * FROM dq.check_results ORDER BY check_order").df()
    total = _scalar(con, "SELECT count(*) FROM clean.crop_production")
    src = con.execute(
        "SELECT source_file, sha256 FROM raw._load_log ORDER BY loaded_at DESC LIMIT 1"
    ).fetchone()

    s = [
        "# Data quality report: district crop production\n",
        f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} by `uv run pula run` from "
        f"`{src[0]}` (sha256 `{src[1][:12]}…`, {total:,} rows). Check definitions live in `sql/dq/`; "
        "evidence behind the thresholds is in `reports/profile.md`.\n",
    ]
    s += _summary(con, results, total)
    s += _yield_effect(con)
    s += _details(results)
    s += _not_added()
    s += _top_three(con, results, total)  # the brief asks for the report to end with these
    return "\n".join(s)


def write_dq_report(con: duckdb.DuckDBPyConnection, path: Path | None = None) -> Path:
    path = path or config.REPORTS_DIR / "dq_report.md"  # resolved at call time so tests can redirect it
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_dq_report(con), encoding="utf-8")
    log.info("Wrote %s", path)
    return path
