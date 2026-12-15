from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from pula import config, rice


def _run_rice_sql(con):
    sql = (config.SQL_DIR / "geo" / "rice_yield.sql").read_text(encoding="utf-8")
    con.execute(sql.replace("{start}", "2010").replace("{end}", "2014"))


def test_yield_is_area_weighted_within_a_year_then_averaged_over_years(con):
    con.execute("CREATE TABLE mart.dim_crop AS SELECT * FROM (VALUES (1, 'RICE'), (2, 'WHEAT')) t(crop_id, crop_key)")
    con.execute(
        """
        CREATE TABLE mart.fact_crop_production AS SELECT * FROM (VALUES
            -- 2010: Kharif 300 t / 100 ha and Summer 10 t / 10 ha -> 310 / 110, not the mean of 3.0 and 1.0
            (1, 2010, 1, 100.0, 300.0, true,  []::VARCHAR[]),
            (1, 2010, 1, 10.0,  10.0,  true,  ['yield_not_outlier_in_series']),
            (1, 2011, 1, 200.0, 400.0, true,  []::VARCHAR[]),
            (1, 2011, 1, 50.0,  999.0, false, []::VARCHAR[]),   -- not in the series: ignored
            (1, 2009, 1, 100.0, 100.0, true,  []::VARCHAR[]),   -- outside the window: ignored
            (1, 2012, 2, 100.0, 900.0, true,  []::VARCHAR[])    -- wheat: ignored
        ) t(district_id, crop_year, crop_id, area_ha, production, in_yield_series, dq_flags)
        """
    )
    _run_rice_sql(con)
    row = con.execute(
        "SELECT rice_yield_t_ha, n_years, years, years_with_outlier_flag FROM mart.rice_yield_district"
    ).fetchone()
    assert row[0] == pytest.approx((310 / 110 + 400 / 200) / 2)
    assert row[1:] == (2, "2010,2011", 1)


@pytest.mark.parametrize(
    "district_id, yield_, polygons, n_years, expected",
    [
        (None, None, 0, None, "no_crop_district"),
        (1, None, 1, None, "no_rice_in_series"),
        (1, 2.5, 2, 5, "parent_value_on_successor"),
        (1, 2.5, 1, 2, "low_coverage"),
        (1, 2.5, 1, 5, "ok"),
    ],
)
def test_status(district_id, yield_, polygons, n_years, expected):
    row = pd.Series({"district_id": district_id, "rice_yield_t_ha": yield_,
                     "polygons_for_district": polygons, "n_years": n_years})
    assert rice._status(row) == expected


def test_geopackage_round_trip(tmp_path):
    layer = gpd.GeoDataFrame(
        {"shape_id": ["a", "b"], "rice_yield_t_ha": [2.5, None], "data_status": ["ok", "no_crop_district"]},
        geometry=[box(80, 20, 81, 21), box(81, 20, 82, 21)], crs="EPSG:4326",
    )
    states = gpd.GeoDataFrame({"boundary_state": ["S"]}, geometry=[box(80, 20, 82, 21)], crs="EPSG:4326")
    path = rice.write_geopackage(layer, states, tmp_path / "out.gpkg")
    rice.write_geopackage(layer, states, path)  # second write replaces, does not append

    back = gpd.read_file(path, layer=rice.LAYER)
    assert len(back) == 2 and back.crs.to_epsg() == 4326
    assert back.set_index("shape_id").loc["a", "rice_yield_t_ha"] == 2.5
    assert len(gpd.read_file(path, layer="states")) == 1
