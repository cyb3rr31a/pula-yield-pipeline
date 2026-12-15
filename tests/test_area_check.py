"""The crop-area plausibility SQL on a tiny hand-built mart."""

from __future__ import annotations

import pytest

from pula import config


def _setup(con):
    con.execute("CREATE SCHEMA IF NOT EXISTS mart")
    con.execute("CREATE TABLE mart.dim_state AS SELECT 1 AS state_id, 'S' AS state_name")
    con.execute(
        "CREATE TABLE mart.dim_district AS SELECT * FROM (VALUES (1, 1, 'BIG', 1997, 2000), (2, 1, 'SMALL', 1997, 2000)) "
        "t(district_id, state_id, district_name, first_year, last_year)"
    )
    con.execute(
        "CREATE TABLE mart.dim_season AS SELECT * FROM (VALUES (1, 'Kharif', false), (4, 'Rabi', false), "
        "(6, 'Whole Year', true)) t(season_id, season, is_whole_year)"
    )
    con.execute(
        "CREATE TABLE mart.boundary_district AS SELECT * FROM (VALUES ('a', 'S', 1000.0), ('b', 'S', 100.0)) "
        "t(shape_id, boundary_state, land_area_ha)"
    )
    con.execute("CREATE TABLE mart.district_geo_match AS SELECT * FROM (VALUES (1, 'a'), (2, 'b')) t(district_id, shape_id)")
    con.execute("CREATE TABLE mart.dim_crop AS SELECT * FROM (VALUES (1, false), (2, true)) t(crop_id, is_aggregate)")
    # BIG 2000: Kharif 500 + Rabi 400 + Whole Year 100 -> peak 600/1000, gross 1000/1000: passes.
    # SMALL 2000: Kharif 80 + Whole Year 30 -> peak 110/100: fails. Ignored: an aggregate crop, a
    # duplicate Whole Year row, and a duplicate Whole Year row whose yield_status says something else
    # (missing production) - only its DQ flag shows it is a duplicate.
    con.execute(
        """
        CREATE TABLE mart.fact_crop_production AS SELECT * FROM (VALUES
            (1, 2000, 1, 1, 500.0, []::VARCHAR[]), (1, 2000, 4, 1, 400.0, []::VARCHAR[]),
            (1, 2000, 6, 1, 100.0, []::VARCHAR[]),
            (2, 2000, 1, 1, 80.0, []::VARCHAR[]), (2, 2000, 6, 1, 30.0, ['production_present']),
            (2, 2000, 6, 1, 999.0, ['whole_year_not_sum_of_seasons']),
            (2, 2000, 6, 1, 999.0, ['production_present', 'whole_year_not_sum_of_seasons']),
            (2, 2000, 4, 2, 999.0, []::VARCHAR[])
        ) t(district_id, crop_year, season_id, crop_id, area_ha, dq_flags)
        """
    )


def _run(con):
    sql = (config.SQL_DIR / "geo" / "area_check.sql").read_text(encoding="utf-8")
    con.execute(sql.replace("{max_peak}", "1.0").replace("{max_gross}", "2.0"))
    return {r[0]: r[1:] for r in con.execute(
        "SELECT district_id, peak_season_ha, gross_cropped_ha, issue FROM mart.district_area_check"
    ).fetchall()}


def test_peak_season_adds_whole_year_to_the_largest_season(con):
    _setup(con)
    out = _run(con)
    assert out[1] == (600.0, 1000.0, None)
    assert out[2] == (110.0, 110.0, "peak_season_exceeds_land")


def test_state_level_uses_all_land_in_the_state(con):
    _setup(con)
    _run(con)
    peak, land = con.execute("SELECT peak_season_ha, land_area_ha FROM mart.state_area_check").fetchone()
    assert land == 1100.0
    assert peak == pytest.approx(710.0)
