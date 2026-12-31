"""District land area (hectares, equal-area projection) and the crop-area plausibility check.

The check needs polygons, so it cannot run in the dq step. It runs in the geo
step and registers itself as a regular DQ check (dq.check_results,
dq.row_flags and the fact table's dq_flags), so it appears in dq_report.md like
every other check. Re-running replaces it rather than adding it twice.
"""

from __future__ import annotations

import json
import logging

import duckdb
import geopandas as gpd
import pandas as pd

from pula import config
from pula.markdown import md_table

log = logging.getLogger(__name__)

CHECK_ID = "crop_area_within_land_area"
CHECK_RULE = (
    f"For each district and year, the land under crops in the busiest season (largest season + Whole Year crops) "
    f"is at most {config.MAX_PEAK_SEASON_SHARE:g}x the district's land area, and gross cropped area over all "
    f"seasons is at most {config.MAX_GROSS_CROPPED_SHARE:g}x. Land area comes from the matched 2021 polygons in "
    "an equal-area projection."
)
CHECK_RATIONALE = (
    "Cross-dataset check between crop statistics and boundaries. Failures have three causes (see geo_report.md): "
    "the district lost territory after 2015, so its 2021 polygon is too small; the district was split during "
    "1997-2015, so its early years describe a larger area; or isolated state-years with inflated areas in the "
    "crop data. Yields are production / area from the crop data and are not changed by the first two, so rows "
    "are flagged, not excluded. The third group needs partner review."
)

# Likely cause of a failing district, from its pattern over time (see _CAUSE_SQL).
CAUSES = {
    "split_during_data_period": (
        "Fails until a new district appears in the same state's crop data, then passes: the early years describe "
        "the larger pre-split district. Its yield series has a territorial break at the split."
    ),
    "territory_lost_after_data_period": (
        "Fails in at least half its years: the 2021 polygon is smaller than the district was in 1997-2015 (Telangana's 2016 "
        "reorganisation, Nagapattinam -> Mayiladuthurai in 2020)."
    ),
    "isolated_years": (
        "Fails in three years or fewer, often together with other districts of the same state in the same year: "
        "most likely an area error in the crop data for that state-year."
    ),
    "recurring_unexplained": (
        "Fails in several but less than half of its years with no split visible in the crop data. Could be a "
        "boundary change not recorded here or repeated area errors; needs review with LGD history and the partner."
    ),
}

_CAUSE_SQL = """
WITH a AS (
    SELECT a.*, d.state_id
    FROM mart.district_area_check a JOIN mart.dim_district d USING (district_id)
),
f AS (
    SELECT district_id, state_id,
           count(*) AS years_reported,
           count(*) FILTER (WHERE issue IS NOT NULL) AS years_failing,
           min(crop_year) FILTER (WHERE issue IS NOT NULL) AS first_fail,
           max(crop_year) FILTER (WHERE issue IS NOT NULL) AS last_fail,
           max(crop_year) AS last_year,
           max(peak_share) AS max_peak_share
    FROM a GROUP BY district_id, state_id
    HAVING count(*) FILTER (WHERE issue IS NOT NULL) > 0
),
c AS (
    SELECT f.*,
           (SELECT string_agg(o.district_name || ' (' || o.first_year || ')', ', ' ORDER BY o.district_name)
              FROM mart.dim_district o
             WHERE o.state_id = f.state_id AND o.district_id <> f.district_id
               AND o.first_year > 1998 AND o.first_year BETWEEN f.last_fail AND f.last_fail + 2) AS new_districts
    FROM f
)
SELECT c.* EXCLUDE (state_id),
       CASE
           WHEN new_districts IS NOT NULL AND last_fail < last_year AND years_failing >= 3 THEN 'split_during_data_period'
           WHEN years_failing >= 0.5 * years_reported AND years_failing > 3 THEN 'territory_lost_after_data_period'
           WHEN years_failing <= 3 THEN 'isolated_years'
           ELSE 'recurring_unexplained'
       END AS likely_cause
FROM c
"""


def land_area_ha(gdf: gpd.GeoDataFrame) -> pd.Series:
    """Polygon area in hectares, computed in an equal-area projection (m^2 / 10,000)."""
    if gdf.crs is None:
        raise ValueError("GeoDataFrame has no CRS; cannot compute area")
    return gdf.geometry.to_crs(config.EQUAL_AREA_CRS).area / 10_000


def _write_land_area(con: duckdb.DuckDBPyConnection, adm2: gpd.GeoDataFrame) -> None:
    areas = pd.DataFrame({"shape_id": adm2["shape_id"], "land_area_ha": land_area_ha(adm2).to_numpy()})
    con.register("_areas", areas)
    con.execute(
        "UPDATE mart.boundary_district AS b SET land_area_ha = a.land_area_ha FROM _areas AS a WHERE a.shape_id = b.shape_id"
    )
    con.unregister("_areas")
    missing = con.execute("SELECT count(*) FROM mart.boundary_district WHERE land_area_ha IS NULL").fetchone()[0]
    if missing:
        raise RuntimeError(f"{missing} boundary polygons have no land area")


def _register_dq_check(con: duckdb.DuckDBPyConnection) -> int:
    """Add (or replace) the check in dq.check_results / dq.row_flags and the fact table's dq_flags."""
    con.execute("DELETE FROM dq.check_results WHERE check_id = ?", [CHECK_ID])
    con.execute("DELETE FROM dq.row_flags WHERE check_id = ?", [CHECK_ID])
    con.execute(
        "UPDATE mart.fact_crop_production SET dq_flags = list_filter(dq_flags, lambda x: x <> ?) "
        "WHERE list_contains(dq_flags, ?)", [CHECK_ID, CHECK_ID]
    )
    con.execute(
        """
        CREATE OR REPLACE TEMP TABLE _area_fail AS
        SELECT f._row_id, d.district_id, f.crop_year
        FROM mart.fact_crop_production AS f
        JOIN mart.district_area_check AS d USING (district_id, crop_year)
        WHERE d.issue IS NOT NULL
        """
    )
    failing = con.execute("SELECT count(*) FROM _area_fail").fetchone()[0]
    examples = con.execute(
        """
        SELECT s.state_name, dd.district_name, a.crop_year, round(a.land_area_ha) AS land_area_ha,
               round(a.peak_season_ha) AS peak_season_ha, round(a.peak_share, 2) AS peak_share,
               round(a.gross_share, 2) AS gross_share, a.issue,
               (SELECT min(x._row_id) FROM _area_fail x
                 WHERE x.district_id = a.district_id AND x.crop_year = a.crop_year) AS _row_id
        FROM mart.district_area_check a
        JOIN mart.dim_district dd USING (district_id) JOIN mart.dim_state s USING (state_id)
        WHERE a.issue IS NOT NULL
        ORDER BY a.peak_share DESC LIMIT 5
        """
    ).df().to_dict(orient="records")
    order = con.execute("SELECT coalesce(max(check_order), 0) + 1 FROM dq.check_results").fetchone()[0]
    con.execute(
        "INSERT INTO dq.check_results VALUES (?, ?, 'consistency', 'warn', 'flag', ?, ?, ?, ?, ?)",
        [order, CHECK_ID, CHECK_RULE, CHECK_RATIONALE, failing, failing == 0, json.dumps(examples, default=str)],
    )
    con.execute(f"INSERT INTO dq.row_flags SELECT '{CHECK_ID}', _row_id, 'warn', 'flag' FROM _area_fail")
    con.execute(
        "UPDATE mart.fact_crop_production SET dq_flags = list_sort(list_append(dq_flags, ?)) "
        "WHERE _row_id IN (SELECT _row_id FROM _area_fail)", [CHECK_ID]
    )
    con.execute("DROP TABLE _area_fail")
    return failing


def area_step(con: duckdb.DuckDBPyConnection, adm2: gpd.GeoDataFrame) -> int:
    sql = (config.SQL_DIR / "geo" / "area_check.sql").read_text(encoding="utf-8")
    sql = sql.replace("{max_peak}", repr(float(config.MAX_PEAK_SEASON_SHARE)))
    sql = sql.replace("{max_gross}", repr(float(config.MAX_GROSS_CROPPED_SHARE)))
    con.begin()
    try:
        _write_land_area(con, adm2)
        con.execute(sql)
        con.execute(f"CREATE OR REPLACE TABLE mart.district_area_issue AS {_CAUSE_SQL}")
        failing = _register_dq_check(con)
        con.commit()
    except Exception:
        con.rollback()
        raise
    flagged = con.execute("SELECT count(*) FROM mart.district_area_check WHERE issue IS NOT NULL").fetchone()[0]
    log.info("Land area computed for %d polygons; %d district-years fail the crop-area check (%d fact rows flagged)",
             len(adm2), flagged, failing)
    return failing


# --------------------------------------------------------------------------- report sections


def _area_validation(con: duckdb.DuckDBPyConnection, adm2: gpd.GeoDataFrame) -> list[str]:
    from pyproj import Geod  # noqa: PLC0415

    total = con.execute("SELECT sum(land_area_ha) FROM mart.boundary_district").fetchone()[0]
    sample = adm2.sample(n=min(40, len(adm2)), random_state=0)
    geod = Geod(ellps="WGS84")
    geodesic = sample.geometry.map(lambda g: abs(geod.geometry_area_perimeter(g)[0]) / 10_000)
    max_diff = float(((land_area_ha(sample) - geodesic).abs() / geodesic).max() * 100)

    ref = pd.read_csv(config.SQL_DIR / "seeds" / "reference_state_area.csv")
    by_state = con.execute("SELECT boundary_state, sum(land_area_ha) AS ha FROM mart.boundary_district GROUP BY 1").df()
    by_state = pd.concat([by_state, pd.DataFrame([{"boundary_state": "India", "ha": total}])])
    cmp = ref.merge(by_state, on="boundary_state", how="left")
    cmp["computed_km2"] = (cmp["ha"] / 100).round(0)
    cmp["difference"] = ((cmp["computed_km2"] / cmp["official_area_km2"] - 1) * 100).map(lambda v: f"{v:+.1f}%")
    states_only = cmp[cmp["boundary_state"] != "India"]
    rel = (states_only["computed_km2"] / states_only["official_area_km2"] - 1).abs()
    close = int((rel <= 0.003).sum())
    off = ", ".join(f"{r.boundary_state} ({r.difference})" for r in states_only[rel > 0.003].itertuples())
    meta_path = config.boundary_meta_path("ADM2")
    api_mean = float(json.loads(meta_path.read_text()).get("meanAreaSqKM", "nan")) if meta_path.exists() else float("nan")
    our_mean = total / 100 / len(adm2)

    return [
        "## Land area\n",
        "Land area is computed in an Albers equal-area projection centred on India (standard parallels 12N and "
        "28N, central meridian 80E), as m^2 / 10,000 = hectares, and stored in `mart.boundary_district.land_area_ha`. "
        "Areas in the files' own CRS (EPSG:4326) would be in square degrees, which shrink towards the poles and are "
        "not an area unit.\n",
        "Checks on the computed areas:\n",
        f"- **Projection error:** on 40 random districts, the projected area differs from the exact geodesic area "
        f"on the WGS84 ellipsoid by at most {max_diff:.4f}%.\n"
        f"- **geoBoundaries' own statistics:** mean district area {our_mean:,.1f} km^2 here vs {api_mean:,.1f} km^2 "
        f"in the geoBoundaries API metadata ({(our_mean / api_mean - 1) * 100:+.2f}%).\n"
        f"- **Published totals:** India {total / 1e6:,.1f} million ha vs 328.7 million ha official. {close} of the "
        f"{len(states_only)} states below are within 0.3%"
        + (f"; the others are {off}, which fits coastline and tidal water (the Sundarbans in West Bengal) being "
           "drawn differently" if off else "")
        + ". The official figures are Census of India 2011 values recalled for this check (see AI_USAGE.md) and "
        "should be confirmed against the Census tables.\n",
        md_table(cmp[["boundary_state", "official_area_km2", "computed_km2", "difference"]]),
    ]


def report_sections(con: duckdb.DuckDBPyConnection, adm2: gpd.GeoDataFrame) -> list[str]:
    q = lambda sql: con.execute(sql).df()  # noqa: E731
    s = _area_validation(con, adm2)

    summary = q(
        """
        SELECT count(*) AS district_years,
               count(*) FILTER (WHERE issue = 'peak_season_exceeds_land') AS peak_season_exceeds_land,
               count(*) FILTER (WHERE issue = 'gross_area_exceeds_limit') AS gross_area_exceeds_limit_only,
               count(DISTINCT district_id) FILTER (WHERE issue IS NOT NULL) AS districts_affected,
               round(median(peak_share), 2) AS median_peak_share,
               round(median(gross_share), 2) AS median_gross_share
        FROM mart.district_area_check
        """
    )
    causes = q(
        """
        SELECT likely_cause, count(*) AS districts, sum(years_failing) AS district_years,
               string_agg(d.district_name, ', ' ORDER BY i.years_failing DESC) AS districts_most_years_first
        FROM mart.district_area_issue i JOIN mart.dim_district d USING (district_id)
        GROUP BY 1 ORDER BY district_years DESC
        """
    )
    causes["districts_most_years_first"] = causes["districts_most_years_first"].map(
        lambda t: t if len(t) <= 80 else t[:77].rsplit(", ", 1)[0] + ", ..."
    )
    splits = q(
        """
        SELECT st.state_name, d.district_name, i.first_fail || '-' || i.last_fail AS years_failing,
               i.new_districts AS new_districts_in_state_that_year, round(i.max_peak_share, 2) AS max_peak_share
        FROM mart.district_area_issue i
        JOIN mart.dim_district d USING (district_id) JOIN mart.dim_state st USING (state_id)
        WHERE likely_cause = 'split_during_data_period'
        ORDER BY i.years_failing DESC
        """
    )
    lost = q(
        """
        SELECT st.state_name, d.district_name, i.years_failing || ' of ' || i.years_reported AS years_failing,
               round(i.max_peak_share, 2) AS max_peak_share
        FROM mart.district_area_issue i
        JOIN mart.dim_district d USING (district_id) JOIN mart.dim_state st USING (state_id)
        WHERE likely_cause = 'territory_lost_after_data_period'
        ORDER BY i.max_peak_share DESC
        """
    )
    clusters = q(
        """
        SELECT st.state_name, a.crop_year, count(*) AS districts_failing,
               string_agg(d.district_name, ', ' ORDER BY d.district_name) AS districts
        FROM mart.district_area_check a
        JOIN mart.district_area_issue i USING (district_id)
        JOIN mart.dim_district d USING (district_id) JOIN mart.dim_state st USING (state_id)
        WHERE a.issue IS NOT NULL AND i.likely_cause IN ('isolated_years', 'recurring_unexplained')
        GROUP BY 1, 2 HAVING count(*) >= 3 ORDER BY districts_failing DESC, st.state_name, a.crop_year
        """
    )
    states = q(
        f"""
        SELECT st.state_name, count(*) AS years,
               round(max(a.peak_share), 2) AS max_peak_share, round(max(a.gross_share), 2) AS max_gross_share,
               count(*) FILTER (WHERE a.peak_share > {config.MAX_PEAK_SEASON_SHARE}
                                   OR a.gross_share > {config.MAX_GROSS_CROPPED_SHARE}) AS years_failing
        FROM mart.state_area_check a JOIN mart.dim_state st USING (state_id)
        GROUP BY 1 ORDER BY max_peak_share DESC LIMIT 8
        """
    )
    tel = q(
        """
        SELECT round(median(a.peak_share), 2) AS district, round(median(s.peak_share), 2) AS state
        FROM mart.district_area_check a
        JOIN mart.dim_district d USING (district_id) JOIN mart.dim_state st USING (state_id)
        JOIN mart.state_area_check s ON s.state_id = st.state_id AND s.crop_year = a.crop_year
        WHERE st.state_name = 'Telangana'
        """
    ).iloc[0]
    mahe = con.execute(
        """
        SELECT round(min(a.land_area_ha)), round(max(a.peak_season_ha)) FROM mart.district_area_check a
        JOIN mart.dim_district d USING (district_id) WHERE d.district_key = 'MAHE'
        """
    ).fetchone()
    n_states_fail = int((states["years_failing"] > 0).sum())

    s.append("\n## Are the reported crop areas plausible?\n")
    s.append(
        "For every matched district and year, the crop data's area was compared with the district's land area "
        "(aggregate crops and duplicate Whole Year rows left out; non-tonne crops included, since their area is "
        "still in hectares). Two measures:\n\n"
        f"- **Peak-season share** = (largest single season + Whole Year crops) / land area. Land in use at one "
        f"time cannot exceed the land, so a share above {config.MAX_PEAK_SEASON_SHARE:g} is a contradiction. "
        "Taking the largest season rather than adding overlapping labels (Kharif vs Autumn/Winter) makes this a "
        "lower bound.\n"
        f"- **Gross share** = all seasons / land area. Double cropping can push this above 1, but India's highest "
        f"cropping intensity is about 1.9 (Punjab) on less than 90% net sown area, so above "
        f"{config.MAX_GROSS_CROPPED_SHARE:g} cannot be explained by double cropping.\n"
    )
    s.append(md_table(summary))
    s.append(
        f"\nThe median district has {summary['median_peak_share'].iloc[0]:.0%} of its land under crops in its "
        "busiest season, which is in line with India's net sown area of a little over 40% of geographic area. "
        + ("Every failure breaches the peak-season rule; none fails on gross area alone.\n"
           if summary["gross_area_exceeds_limit_only"].iloc[0] == 0
           else f"{summary['gross_area_exceeds_limit_only'].iloc[0]} district-years fail on gross area alone.\n")
    )
    s.append(
        "**Why districts fail.** Classified from each district's pattern over time "
        "(`mart.district_area_issue`):\n"
    )
    s.append(md_table(causes))
    s.append("\n" + "\n".join(f"- `{k}`: {v}" for k, v in CAUSES.items()) + "\n")
    s.append(
        "\n**1. Splits during the data period.** These districts stop failing within two years of new districts "
        "appearing in the same state's crop data (the column lists every new district in the state, not only "
        "those carved from this one). That fits the crop data being right and the comparison polygon being the "
        "post-split one:\n"
    )
    s.append(md_table(splits))
    s.append(
        "\n**2. Territory lost after the data period.** These fail in most years. In Telangana the median "
        f"district-year has a peak-season share of {tel['district']:.2f}, against {tel['state']:.2f} for the "
        "state as a whole: the crop data is consistent at state level, but the 2021 polygons for Mahbubnagar, "
        "Karimnagar, Medak and the others cover only part of the 2014 districts.\n"
    )
    s.append(md_table(lost))
    s.append(
        "\n**3. Isolated and recurring failures.** Several districts of one state failing in the same year "
        "points to a state-level reporting problem rather than boundaries. State-years with three or more such "
        "districts:\n"
    )
    s.append(md_table(clusters))
    if mahe and mahe[0]:
        s.append(
            f"\nMahe (Puducherry) is the most extreme single case: up to {mahe[1]:,.0f} ha of crops in one season "
            f"on {mahe[0]:,.0f} ha of land. Mahe is a town of about 9 km^2, so the polygon is right and the crop "
            "areas are wrong.\n"
        )
    s.append(
        "\n**State-level check.** Splits inside a state do not change the state's land, so the same test at state "
        f"level isolates crop-data problems from boundary problems. {n_states_fail} state(s) fail in any year; the "
        "highest shares:\n"
    )
    s.append(md_table(states))
    s.append(
        "\n**What this means for the yield series.**\n\n"
        "1. Yields are production / area from the crop data, so causes 1 and 2 do not change any yield value. The "
        "rows are flagged (`crop_area_within_land_area` in `dq_flags`) rather than excluded.\n"
        "2. Cause 1 does matter for pricing: a district split during the period has a series whose early years "
        "cover more land than its later years. Its long-run average mixes two territories and should be rebuilt "
        "from the parent and child series, or start at the split.\n"
        "3. Wherever area is used as a weight or exposure measure, shrunken 2021 polygons overstate cropping "
        "intensity. The fix is boundaries from the data period (Census 2011 districts) or an LGD parent-child "
        "crosswalk.\n"
        "4. The isolated and recurring failures (state-years such as Madhya Pradesh 2009, Odisha 2012 and Tamil "
        "Nadu 1998-2000, and Mahe) should go back to the partner. If the areas are inflated, the yields in those "
        "rows are understated, which would look like a bad year to an index product.\n"
    )
    return s
