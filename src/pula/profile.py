"""Profile the raw crop data and write reports/profile.md.

This runs before any cleaning rules exist, so it only trims text and TRY_CASTs
numbers on the fly. Its job is to show what the delivery actually contains so
the cleaning, unit and DQ decisions are based on evidence.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

from pula import config

log = logging.getLogger(__name__)

PROFILE_PATH = config.REPORTS_DIR / "profile.md"

# Trimmed text and parsed numbers over the raw layer. Nothing is persisted.
_PROFILE_VIEW = """
CREATE OR REPLACE TEMP VIEW _p AS
SELECT
    _row_id,
    -- DuckDB identifiers are case-insensitive, so raw columns get a prefix to avoid
    -- clashing with the parsed ones (Area vs area).
    State_Name, District_Name, Crop_Year,
    Season     AS raw_season,
    Crop       AS raw_crop,
    Area       AS raw_area,
    Production AS raw_production,
    trim(State_Name)                     AS state,
    trim(District_Name)                  AS district,
    upper(trim(District_Name))           AS district_key,
    TRY_CAST(trim(Crop_Year) AS INTEGER) AS year,
    trim(Season)                         AS season,
    trim(Crop)                           AS crop,
    TRY_CAST(trim(Area) AS DOUBLE)       AS area,
    TRY_CAST(trim(Production) AS DOUBLE) AS production
FROM raw.crop_production
"""


def _md_table(df: pd.DataFrame, max_rows: int | None = None) -> str:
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
        if isinstance(v, int):
            return str(v) if "year" in col else f"{v:,}"
        if isinstance(v, float):
            return f"{v:,.3f}" if abs(v) < 1000 else f"{v:,.0f}"
        return str(v).replace("|", "\\|")

    cols = [str(c) for c in shown.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += [
        "| " + " | ".join(fmt(v, c) for v, c in zip(row, cols)) + " |"
        for row in shown.itertuples(index=False)
    ]
    if max_rows is not None and len(df) > max_rows:
        lines.append(f"\n_{len(df) - max_rows:,} more rows not shown._")
    return "\n".join(lines) + "\n"


def _q(con: duckdb.DuckDBPyConnection, sql: str) -> pd.DataFrame:
    return con.execute(sql).df()


def build_profile(con: duckdb.DuckDBPyConnection) -> str:
    con.execute(_PROFILE_VIEW)
    s: list[str] = []
    total = con.execute("SELECT count(*) FROM _p").fetchone()[0]
    src = con.execute(
        "SELECT source_file, sha256, row_count FROM raw._load_log ORDER BY loaded_at DESC LIMIT 1"
    ).fetchone()

    s.append("# Raw data profile: crop_production.csv\n")
    s.append(
        f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} from `raw.crop_production` "
        f"(`{src[0]}`, sha256 `{src[1][:12]}…`, {total:,} rows).\n"
        "Text is trimmed and numbers are parsed with TRY_CAST for profiling only; no cleaning rules are applied.\n"
    )

    # 1. Completeness and parseability
    s.append("## 1. Nulls and unparseable values per column\n")
    s.append(_md_table(_q(con, """
        SELECT col AS "column", nulls, blank_after_trim, unparseable_numbers
        FROM (
            SELECT 'State_Name' col, count(*) FILTER (State_Name IS NULL) nulls, count(*) FILTER (trim(State_Name) = '') blank_after_trim, NULL::BIGINT unparseable_numbers FROM _p
            UNION ALL SELECT 'District_Name', count(*) FILTER (District_Name IS NULL), count(*) FILTER (trim(District_Name) = ''), NULL FROM _p
            UNION ALL SELECT 'Crop_Year', count(*) FILTER (Crop_Year IS NULL), count(*) FILTER (trim(Crop_Year) = ''), count(*) FILTER (Crop_Year IS NOT NULL AND year IS NULL) FROM _p
            UNION ALL SELECT 'Season', count(*) FILTER (raw_season IS NULL), count(*) FILTER (trim(raw_season) = ''), NULL FROM _p
            UNION ALL SELECT 'Crop', count(*) FILTER (raw_crop IS NULL), count(*) FILTER (trim(raw_crop) = ''), NULL FROM _p
            UNION ALL SELECT 'Area', count(*) FILTER (raw_area IS NULL), count(*) FILTER (trim(raw_area) = ''), count(*) FILTER (raw_area IS NOT NULL AND area IS NULL) FROM _p
            UNION ALL SELECT 'Production', count(*) FILTER (raw_production IS NULL), count(*) FILTER (trim(raw_production) = ''), count(*) FILTER (raw_production IS NOT NULL AND production IS NULL) FROM _p
        )
    """)))
    s.append("Distinct raw values of Area/Production that do not parse as numbers:\n")
    s.append(_md_table(_q(con, """
        SELECT 'Area' AS "column", raw_area AS raw_value, count(*) AS rows FROM _p WHERE raw_area IS NOT NULL AND area IS NULL GROUP BY 1, 2
        UNION ALL
        SELECT 'Production', raw_production, count(*) FROM _p WHERE raw_production IS NOT NULL AND production IS NULL GROUP BY 1, 2
        ORDER BY rows DESC
    """), 20))

    # 2. Years
    s.append("## 2. Crop years\n")
    s.append(_md_table(_q(con, """
        SELECT year, count(*) AS rows, count(DISTINCT state) AS states, count(DISTINCT state || '|' || district_key) AS districts
        FROM _p GROUP BY year ORDER BY year
    """)))

    # 3. Seasons (raw value shown in quotes so padding is visible)
    s.append("## 3. Season values\n")
    s.append(_md_table(_q(con, """
        SELECT '`' || raw_season || '`' AS raw_value, length(raw_season) AS raw_length, season AS trimmed, count(*) AS rows
        FROM _p GROUP BY raw_season, season ORDER BY rows DESC
    """)))

    # 4. Geography
    s.append("## 4. States and districts\n")
    s.append(_md_table(_q(con, """
        SELECT count(DISTINCT state) AS states,
               count(DISTINCT state || '|' || district_key) AS state_district_pairs,
               count(DISTINCT district_key) AS distinct_district_names
        FROM _p
    """)))
    s.append("\n### States\n")
    s.append(_md_table(_q(con, """
        SELECT '`' || State_Name || '`' AS raw_value, count(DISTINCT district_key) AS districts, count(*) AS rows,
               min(year) AS first_year, max(year) AS last_year
        FROM _p GROUP BY State_Name ORDER BY State_Name
    """)))
    s.append("\n### District names that appear under more than one state\n")
    s.append(_md_table(_q(con, """
        SELECT district_key AS district, string_agg(DISTINCT state, '; ' ORDER BY state) AS states, count(DISTINCT state) AS n_states
        FROM _p GROUP BY district_key HAVING count(DISTINCT state) > 1 ORDER BY n_states DESC, district
    """), 40))
    s.append("\n### District names with more than one raw spelling (case or spacing)\n")
    s.append(_md_table(_q(con, """
        SELECT state, district_key, string_agg(DISTINCT '`' || District_Name || '`', ', ') AS raw_spellings
        FROM _p GROUP BY state, district_key HAVING count(DISTINCT District_Name) > 1 ORDER BY state, district_key
    """), 40))
    s.append("\n### Districts with the fewest years of data\n")
    s.append(_md_table(_q(con, """
        SELECT state, district, count(DISTINCT year) AS n_years, min(year) AS first_year, max(year) AS last_year, count(*) AS rows
        FROM _p GROUP BY state, district ORDER BY n_years, state, district
    """), 25))

    # 5. Zero / negative / missing measures
    s.append("## 5. Zero, negative and missing measures\n")
    s.append(_md_table(_q(con, """
        SELECT 'Area IS NULL' AS condition, count(*) FILTER (area IS NULL) AS rows FROM _p
        UNION ALL SELECT 'Area = 0', count(*) FILTER (area = 0) FROM _p
        UNION ALL SELECT 'Area < 0', count(*) FILTER (area < 0) FROM _p
        UNION ALL SELECT 'Production IS NULL', count(*) FILTER (production IS NULL) FROM _p
        UNION ALL SELECT 'Production = 0', count(*) FILTER (production = 0) FROM _p
        UNION ALL SELECT 'Production < 0', count(*) FILTER (production < 0) FROM _p
        UNION ALL SELECT 'Area = 0 AND Production > 0', count(*) FILTER (area = 0 AND production > 0) FROM _p
        UNION ALL SELECT 'Area > 0 AND Production = 0', count(*) FILTER (area > 0 AND production = 0) FROM _p
        UNION ALL SELECT 'Area < 1 ha AND Production > 0', count(*) FILTER (area > 0 AND area < 1 AND production > 0) FROM _p
    """)))
    s.append("\nMissing production by year (share of rows):\n")
    s.append(_md_table(_q(con, """
        SELECT year, count(*) FILTER (production IS NULL) AS missing, count(*) AS rows,
               round(100.0 * count(*) FILTER (production IS NULL) / count(*), 1) AS pct_missing
        FROM _p GROUP BY year ORDER BY year
    """)))

    # 6. Crops and units: production/area per crop exposes non-tonne units.
    s.append("## 6. Crops and implied yield (production ÷ area)\n")
    s.append(
        "If production were in tonnes for every crop, these ratios would be tonnes per hectare. "
        "Ratios far outside the agronomic range point to a different unit. Only rows with area > 0 and production > 0 are used.\n"
    )
    s.append(_md_table(_q(con, """
        SELECT crop,
               count(*) AS rows,
               count(*) FILTER (production IS NULL) AS prod_null,
               count(DISTINCT state || '|' || district_key) AS districts,
               quantile_cont(production / area, 0.05) FILTER (area > 0 AND production > 0) AS p05,
               quantile_cont(production / area, 0.50) FILTER (area > 0 AND production > 0) AS median,
               quantile_cont(production / area, 0.95) FILTER (area > 0 AND production > 0) AS p95,
               max(production / area) FILTER (area > 0 AND production > 0) AS max
        FROM _p GROUP BY crop ORDER BY median DESC NULLS LAST
    """)))
    s.append("\n### Crop names with more than one raw spelling\n")
    s.append(_md_table(_q(con, """
        SELECT upper(crop) AS crop_key, string_agg(DISTINCT '`' || raw_crop || '`', ', ') AS raw_spellings
        FROM _p GROUP BY upper(crop) HAVING count(DISTINCT raw_crop) > 1 ORDER BY crop_key
    """)))

    # 7. Duplicates
    s.append("## 7. Duplicates\n")
    s.append(_md_table(_q(con, """
        SELECT 'exact duplicate raw rows' AS kind, coalesce(sum(n - 1), 0)::BIGINT AS extra_rows, count(*) AS groups
        FROM (
            SELECT count(*) n FROM _p
            GROUP BY State_Name, District_Name, Crop_Year, raw_season, raw_crop, raw_area, raw_production
            HAVING count(*) > 1
        )
    """)))
    s.append(_md_table(_q(con, """
        SELECT 'natural key (state, district, year, season, crop) after trim + upper' AS kind,
               coalesce(sum(n - 1), 0)::BIGINT AS extra_rows, count(*) AS groups
        FROM (SELECT count(*) n FROM _p GROUP BY upper(state), district_key, year, upper(season), upper(crop) HAVING count(*) > 1)
    """)))
    s.append("\nExamples of natural-key duplicates:\n")
    s.append(_md_table(_q(con, """
        SELECT _row_id, state, district, year, season, crop, area, production
        FROM _p
        QUALIFY count(*) OVER (PARTITION BY upper(state), district_key, year, upper(season), upper(crop)) > 1
        ORDER BY state, district, year, season, crop, _row_id
    """), 20))

    # 8. Season overlap: Whole Year alongside seasonal rows
    s.append("## 8. 'Whole Year' rows alongside seasonal rows\n")
    s.append(
        "A district-crop-year with both a 'Whole Year' row and a seasonal row may count the same area twice "
        "if the two are summed.\n"
    )
    s.append(_md_table(_q(con, """
        WITH g AS (
            SELECT state, district_key, year, crop,
                   bool_or(season = 'Whole Year') AS has_whole,
                   bool_or(season <> 'Whole Year') AS has_seasonal
            FROM _p GROUP BY ALL
        )
        SELECT count(*) AS district_crop_years,
               count(*) FILTER (has_whole) AS with_whole_year,
               count(*) FILTER (has_whole AND has_seasonal) AS whole_year_and_seasonal
        FROM g
    """)))
    s.append("\nCrops most often reported both ways:\n")
    s.append(_md_table(_q(con, """
        WITH g AS (
            SELECT state, district_key, year, crop,
                   bool_or(season = 'Whole Year') AS has_whole, bool_or(season <> 'Whole Year') AS has_seasonal
            FROM _p GROUP BY ALL
        )
        SELECT crop, count(*) AS district_crop_years_both FROM g WHERE has_whole AND has_seasonal
        GROUP BY crop ORDER BY 2 DESC
    """), 15))

    s.append("\nIs the 'Whole Year' row the sum of the seasonal rows? (area within 1 ha, production within 1 unit)\n")
    s.append(_md_table(_q(con, """
        WITH g AS (
            SELECT state, district_key, year, crop,
                   sum(area) FILTER (season = 'Whole Year')        AS whole_area,
                   sum(area) FILTER (season <> 'Whole Year')       AS seasonal_area,
                   sum(production) FILTER (season = 'Whole Year')  AS whole_prod,
                   sum(production) FILTER (season <> 'Whole Year') AS seasonal_prod
            FROM _p GROUP BY ALL
            HAVING bool_or(season = 'Whole Year') AND bool_or(season <> 'Whole Year')
        )
        SELECT count(*) AS overlapping_groups,
               count(*) FILTER (abs(whole_area - seasonal_area) <= 1) AS area_equals_sum,
               count(*) FILTER (abs(whole_area - seasonal_area) <= 1 AND abs(whole_prod - seasonal_prod) <= 1) AS area_and_production_equal_sum
        FROM g
    """)))
    s.append("\nBy state and year:\n")
    s.append(_md_table(_q(con, """
        WITH g AS (
            SELECT state, district_key, year, crop,
                   sum(area) FILTER (season = 'Whole Year')  AS whole_area,
                   sum(area) FILTER (season <> 'Whole Year') AS seasonal_area
            FROM _p GROUP BY ALL
            HAVING bool_or(season = 'Whole Year') AND bool_or(season <> 'Whole Year')
        )
        SELECT state, year, count(*) AS groups, count(*) FILTER (abs(whole_area - seasonal_area) <= 1) AS area_equals_sum
        FROM g GROUP BY ALL ORDER BY groups DESC
    """), 15))

    # 9. Series coverage for yield
    s.append("## 9. Length of yield series per district, crop and season\n")
    s.append(
        "Number of years with a usable yield (area > 0 and production > 0). Short series give unreliable "
        "insurance averages.\n"
    )
    s.append(_md_table(_q(con, """
        WITH series AS (
            SELECT state, district_key, season, crop, count(DISTINCT year) AS n_years
            FROM _p WHERE area > 0 AND production > 0 GROUP BY ALL
        )
        SELECT CASE WHEN n_years < 5 THEN '1-4' WHEN n_years < 10 THEN '5-9' WHEN n_years < 15 THEN '10-14' ELSE '15+' END AS years_of_data,
               count(*) AS series
        FROM series GROUP BY 1 ORDER BY min(n_years)
    """)))

    # 10. Rice specifically (Part C output)
    s.append("## 10. Rice, 2010–2014\n")
    s.append(_md_table(_q(con, """
        SELECT year, season, count(*) AS rows, count(*) FILTER (production IS NULL) AS prod_null,
               quantile_cont(production / area, 0.5) FILTER (area > 0 AND production > 0) AS median_t_per_ha,
               max(production / area) FILTER (area > 0 AND production > 0) AS max_t_per_ha
        FROM _p WHERE crop = 'Rice' AND year BETWEEN 2010 AND 2014 GROUP BY ALL ORDER BY year, season
    """)))
    # 11. Units by state: the same crop can be reported in different units by different states.
    s.append("## 11. Implied yield by state for crops with suspected non-tonne units\n")
    s.append(
        "data.gov.in reports coconut in nuts and cotton/jute/mesta in bales. A state-level median far from the "
        "others suggests that state used a different unit.\n"
    )
    s.append(_md_table(_q(con, """
        SELECT crop, state, count(*) AS rows,
               quantile_cont(production / area, 0.5) AS median_ratio,
               min(production / area) AS min_ratio, max(production / area) AS max_ratio
        FROM _p
        WHERE crop IN ('Coconut', 'Cotton(lint)', 'Kapas', 'Jute', 'Mesta', 'Jute & mesta', 'Sannhamp')
          AND area > 0 AND production > 0
        GROUP BY ALL ORDER BY crop, median_ratio
    """)))

    # 12. Zero production
    s.append("## 12. Production = 0 with area > 0\n")
    s.append("Crops where no row in any state has production > 0 (production is never really reported):\n")
    s.append(_md_table(_q(con, """
        SELECT crop, count(*) AS rows, count(*) FILTER (production IS NULL) AS prod_null,
               count(*) FILTER (production = 0) AS prod_zero
        FROM _p GROUP BY crop HAVING count(*) FILTER (production > 0) = 0 ORDER BY rows DESC
    """)))
    s.append("\nZero-production rows by state and year (top 15):\n")
    s.append(_md_table(_q(con, """
        SELECT state, year, count(*) FILTER (production = 0 AND area > 0) AS zero_prod_rows, count(*) AS rows
        FROM _p GROUP BY ALL HAVING zero_prod_rows > 0 ORDER BY zero_prod_rows DESC
    """), 15))

    # 13. Aggregate rows and overlapping crop names
    s.append("## 13. Aggregate and overlapping crop categories\n")
    s.append(_md_table(_q(con, """
        SELECT crop, count(*) AS rows, count(DISTINCT state) AS states, min(year) AS first_year, max(year) AS last_year
        FROM _p WHERE crop IN ('Total foodgrain', 'Pulses total', 'Oilseeds total', 'Paddy', 'Rice')
        GROUP BY crop ORDER BY crop
    """)))
    s.append(_md_table(_q(con, """
        SELECT count(*) AS district_years_with_both_rice_and_paddy
        FROM (SELECT state, district_key, year FROM _p WHERE crop IN ('Rice', 'Paddy')
              GROUP BY ALL HAVING count(DISTINCT crop) > 1)
    """)))

    # 14. Extreme implied yields for main crops
    s.append("## 14. Highest implied yields for Rice, Wheat, Maize and Sugarcane\n")
    s.append(_md_table(_q(con, """
        SELECT _row_id, crop, state, district, year, season, area, production, production / area AS ratio
        FROM _p WHERE crop IN ('Rice', 'Wheat', 'Maize', 'Sugarcane') AND area > 0 AND production > 0
        QUALIFY row_number() OVER (PARTITION BY crop ORDER BY production / area DESC) <= 5
        ORDER BY crop, ratio DESC
    """)))
    return "\n".join(s)


def write_profile(con: duckdb.DuckDBPyConnection, path: Path = PROFILE_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_profile(con), encoding="utf-8")
    log.info("Wrote %s", path)
    return path
