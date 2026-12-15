from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import box

from pula import config
from pula.area import land_area_ha


def test_one_square_kilometre_is_100_hectares():
    # A 1 km x 1 km square built in the equal-area CRS, then stored in WGS84 like the boundary files.
    square = gpd.GeoDataFrame(geometry=[box(0, 0, 1000, 1000)], crs=config.EQUAL_AREA_CRS).to_crs("EPSG:4326")
    assert land_area_ha(square).iloc[0] == pytest.approx(100, rel=1e-6)


def test_area_is_correct_far_from_the_projection_centre():
    # 10 km x 10 km in Ladakh (34N, 77E) and in Kanyakumari (8N, 77.5E): both 10,000 ha.
    for lon, lat in ((77.0, 34.0), (77.5, 8.0)):
        local = f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m"
        sq = gpd.GeoDataFrame(geometry=[box(0, 0, 10_000, 10_000)], crs=local).to_crs("EPSG:4326")
        assert land_area_ha(sq).iloc[0] == pytest.approx(10_000, rel=1e-4)


def test_degrees_are_not_hectares():
    sq = gpd.GeoDataFrame(geometry=[box(80, 20, 81, 21)], crs="EPSG:4326")
    ha = land_area_ha(sq).iloc[0]
    assert 1.0e6 < ha < 1.2e6  # ~104 km x 111 km, not "1"


def test_missing_crs_is_rejected():
    with pytest.raises(ValueError, match="no CRS"):
        land_area_ha(gpd.GeoDataFrame(geometry=[box(0, 0, 1, 1)]))
