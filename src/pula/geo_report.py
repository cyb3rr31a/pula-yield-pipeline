"""Render reports/geo_report.md from the geo match tables (and, later, district areas)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from pula import config
from pula.markdown import md_table

log = logging.getLogger(__name__)


def _pct(part: float, whole: float) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def _match_rate(con) -> list[str]:
    r = con.execute(
        """
        WITH d AS (
            SELECT d.district_id,
                   EXISTS (SELECT 1 FROM mart.district_geo_match m WHERE m.district_id = d.district_id) AS matched,
                   NOT EXISTS (SELECT 1 FROM mart.district_geo_failure u WHERE u.district_id = d.district_id) AS auto_matched
            FROM mart.dim_district AS d
        )
        SELECT count(*) AS districts,
               count(*) FILTER (WHERE auto_matched) AS auto_districts,
               count(*) FILTER (WHERE matched) AS final_districts,
               (SELECT count(*) FROM mart.fact_crop_production) AS rows,
               (SELECT count(*) FROM mart.fact_crop_production f JOIN d USING (district_id) WHERE d.auto_matched) AS auto_rows,
               (SELECT count(*) FROM mart.fact_crop_production f JOIN d USING (district_id) WHERE d.matched) AS final_rows,
               (SELECT sum(area_ha) FROM mart.fact_crop_production WHERE in_yield_series) AS area,
               (SELECT sum(area_ha) FROM mart.fact_crop_production f JOIN d USING (district_id)
                 WHERE in_yield_series AND d.auto_matched) AS auto_area,
               (SELECT sum(area_ha) FROM mart.fact_crop_production f JOIN d USING (district_id)
                 WHERE in_yield_series AND d.matched) AS final_area
        FROM d
        """
    ).fetchone()
    districts, auto_d, final_d, rows, auto_r, final_r, area, auto_a, final_a = r
    table = (
        "| | districts | fact rows | crop area in the yield series |\n|---|---|---|---|\n"
        f"| Automatic matching only | {auto_d:,} of {districts:,} ({_pct(auto_d, districts)}) | "
        f"{_pct(auto_r, rows)} | {_pct(auto_a, area)} |\n"
        f"| With the reviewed alias seed | {final_d:,} of {districts:,} ({_pct(final_d, districts)}) | "
        f"{_pct(final_r, rows)} | {_pct(final_a, area)} |\n"
    )
    return [
        "## Match rate\n",
        "Each district in the crop data (a state + district name pair) is matched to one or more geoBoundaries "
        "ADM2 polygons. Automatic matching uses exact names, names with spaces removed, and fuzzy matching; "
        "the alias seed `sql/seeds/district_alias.csv` holds reviewed fixes for the rest, each with a reason.\n",
        table,
    ]


def _methods(con) -> list[str]:
    df = con.execute(
        """
        SELECT match_method, count(DISTINCT district_id) AS districts, count(*) AS polygons,
               min(match_score) AS min_score
        FROM mart.district_geo_match GROUP BY 1
        ORDER BY CASE match_method WHEN 'exact' THEN 1 WHEN 'normalised' THEN 2 WHEN 'fuzzy' THEN 3
                                   WHEN 'alias' THEN 4 ELSE 5 END
        """
    ).df()
    return [
        "## How districts were matched\n",
        md_table(df),
        "\n`normalised` = same name once spaces and the word DISTRICT are removed (Kushi Nagar = Kushinagar). "
        "`alias_split` = a district split after 2015 with no successor keeping its name, mapped to all its "
        "successor polygons.\n",
    ]


def _failures(con) -> list[str]:
    df = con.execute(
        """
        SELECT reason, count(*) AS districts,
               count(*) FILTER (WHERE resolved_by IS NOT NULL) AS resolved,
               string_agg(d.district_name, ', ' ORDER BY d.district_name) AS examples
        FROM mart.district_geo_failure JOIN mart.dim_district d USING (district_id)
        GROUP BY reason ORDER BY districts DESC
        """
    ).df()
    df["examples"] = df["examples"].map(lambda s: s if len(s) <= 90 else s[:87].rsplit(", ", 1)[0] + ", ...")
    still = int(df["districts"].sum() - df["resolved"].sum())
    return [
        "## Districts the automatic matcher could not place\n",
        f"All of them are listed in `reports/unmatched_districts.csv` with the reason, the closest polygon name, "
        f"how they were resolved and how to resolve that type of failure. {still} remain unmatched after review.\n",
        md_table(df),
    ]


def _fuzzy(con) -> list[str]:
    df = con.execute(
        """
        SELECT s.state_name, d.district_name AS crop_name, b.shape_name AS polygon_name, m.match_score
        FROM mart.district_geo_match m
        JOIN mart.dim_district d USING (district_id) JOIN mart.dim_state s USING (state_id)
        JOIN mart.boundary_district b USING (shape_id)
        WHERE m.match_method = 'fuzzy' ORDER BY m.match_score, s.state_name
        """
    ).df()
    return [
        "## Fuzzy matches (for review)\n",
        f"Fuzzy matching (rapidfuzz `token_sort_ratio` of 85 or more, within the same state, only against polygons "
        f"no exact match had claimed) placed {len(df)} districts. All were checked by eye; the lowest scores are "
        "transliteration variants, not different districts.\n",
        md_table(df),
    ]


def _coverage(con) -> list[str]:
    df = con.execute(
        """
        SELECT b.boundary_state AS state,
               count(DISTINCT m.district_id) AS crop_districts_matched_here,
               count(*) AS polygons_2021,
               count(*) FILTER (WHERE m.shape_id IS NULL) AS polygons_without_crop_data
        FROM mart.boundary_district b
        LEFT JOIN mart.district_geo_match m USING (shape_id)
        GROUP BY 1
        HAVING polygons_without_crop_data > 0
        ORDER BY polygons_without_crop_data DESC, state
        """
    ).df()
    unused = int(df["polygons_without_crop_data"].sum())
    return [
        "## A name match is not a territory match\n",
        "The boundaries are a 2021 snapshot; the crop data covers 1997-2015. Many districts were split in "
        "between, and in most splits the parent kept its name. Adilabad in Telangana, for example, matches the "
        "2021 Adilabad polygon exactly, but in 2014 it also covered what are now Mancherial, Nirmal and "
        "Komaram Bheem. The name match is right; the polygon is smaller than the district the data describes.\n",
        f"{unused} polygons have no crop data. Some belong to areas the crop data never covers (Delhi, "
        "Lakshadweep, Daman, Diu); most are districts created after 2015, whose land was reported under a "
        "parent district. States with such polygons:\n",
        md_table(df),
        "\nEffect: the yield of a matched district is still correct (it is a ratio), but on the map the new "
        "districts appear as having no data, and any comparison of crop area with polygon land area overstates "
        "the cropped share for parents that lost territory. The land-area check below shows how large this is. "
        "The fix is historical boundaries for the data period (for example Census 2011 districts) or an LGD "
        "parent-child crosswalk to dissolve successor polygons back into their 2015 parents.\n",
    ]


def _boundary_issues(con) -> list[str]:
    dna, dna_ha = con.execute(
        "SELECT count(*), sum(land_area_ha) FROM mart.boundary_district WHERE upper(shape_name) LIKE '%DATA NOT AVAILABLE%'"
    ).fetchone()
    return [
        "## Problems found in the boundary files\n",
        "- **No parent state on ADM2.** The district file has no state column, so each polygon was assigned to "
        "the state containing its representative point. Seven district names occur in two states (Aurangabad, "
        "Balrampur, Bijapur, Bilaspur, Hamirpur, Pratapgarh, Raigarh); matching within the state keeps them apart.\n"
        "- **Yanam is assigned to Andhra Pradesh.** Yanam is an enclave of Puducherry, but the ADM1 Andhra "
        "Pradesh polygon covers it. Fixed with a cross-state alias, and flagged as a file problem.\n"
        + (f"- **A polygon named \"DATA NOT AVAILABLE\"** ({dna}) in Ladakh"
           + (f", {dna_ha / 1e6:.1f} million ha" if dna_ha else "")
           + ". It matches no crop district, so it has no yield; it stays in the GeoPackage with `data_status` "
           "`no_crop_district` and is counted in the India land total, as the official total also includes "
           "areas under dispute.\n" if dna else "")
        + "- **Older names in places.** geoBoundaries uses Jyotiba Phule Nagar, Mahamaya Nagar and Kanshiram Nagar "
        "for Amroha, Hathras and Kasganj, names those districts dropped in 2012.\n",
    ]


def build_geo_report(con: duckdb.DuckDBPyConnection, extra_sections: list[str] | None = None) -> str:
    meta = Path(config.boundary_meta_path("ADM2"))
    source = "geoBoundaries gbOpen IND ADM2"
    if meta.exists():
        import json  # noqa: PLC0415

        m = json.loads(meta.read_text())
        source += f" (boundary year {m.get('boundaryYear')}, source {m.get('boundarySource')}, {m.get('_downloaded_variant')} geometry)"
    s = [
        "# Geospatial report: districts and boundaries\n",
        f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} by `uv run pula run`. Boundaries: {source}.\n",
    ]
    s += _match_rate(con)
    s += _methods(con)
    s += _failures(con)
    s += _coverage(con)
    s += extra_sections or []
    s += _fuzzy(con)
    s += _boundary_issues(con)
    return "\n".join(s)


def write_geo_report(con: duckdb.DuckDBPyConnection, path: Path | None = None, extra_sections: list[str] | None = None) -> Path:
    path = path or config.REPORTS_DIR / "geo_report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_geo_report(con, extra_sections), encoding="utf-8")
    log.info("Wrote %s", path)
    return path
