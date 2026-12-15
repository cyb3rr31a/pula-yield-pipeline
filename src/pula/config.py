"""Paths and source settings. One place to change where things live."""

from __future__ import annotations

import os
from pathlib import Path

# src/pula/config.py -> project root is two levels above the package.
PROJECT_ROOT = Path(os.environ.get("PULA_HOME", Path(__file__).resolve().parents[2]))

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = Path(os.environ.get("PULA_DB", DATA_DIR / "pula.duckdb"))
SQL_DIR = PROJECT_ROOT / "sql"
REPORTS_DIR = PROJECT_ROOT / "reports"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"

# Crop statistics (Kaggle mirror of data.gov.in district-wise crop production).
KAGGLE_DATASET = "abhinand05/crop-production-in-india"
CROP_CSV = RAW_DIR / "crop_production.csv"
CROP_COLUMNS = [
    "State_Name",
    "District_Name",
    "Crop_Year",
    "Season",
    "Crop",
    "Area",
    "Production",
]
# Row count stated in the assignment brief. A mismatch is logged, not fatal:
# the partner may legitimately resend a different file.
EXPECTED_CROP_ROWS = 246_091
# A new delivery with more than this share fewer rows than the last load is
# refused unless --allow-row-drop is given (likely a truncated file).
MAX_ROW_DROP = 0.2

# geoBoundaries (gbOpen) India boundaries.
GEOBOUNDARIES_API = "https://www.geoboundaries.org/api/current/gbOpen/IND/{level}/"
BOUNDARY_LEVELS = ("ADM1", "ADM2")


# Albers equal-area conic centred on India (standard parallels 12N and 28N,
# central meridian 80E). Equal-area, so polygon areas in m^2 are exact up to
# floating point; checked against geodesic areas (max difference 0.0007%).
# ESRI:102028 "Asia South Albers" is also equal-area but centred on 125E
# (South-East Asia), so its shapes are more distorted over India.
# Areas in EPSG:4326 would be in square degrees and meaningless.
EQUAL_AREA_CRS = "+proj=aea +lat_0=24 +lon_0=80 +lat_1=12 +lat_2=28 +datum=WGS84 +units=m +no_defs"
# Cross-dataset plausibility thresholds for crop area vs district land area.
MAX_PEAK_SEASON_SHARE = 1.0   # land under crops in one season cannot exceed the land
MAX_GROSS_CROPPED_SHARE = 2.0  # India's highest cropping intensity is ~1.9 (Punjab) on <90% net sown


def boundary_path(level: str) -> Path:
    return RAW_DIR / f"geoBoundaries-IND-{level}.geojson"


def boundary_meta_path(level: str) -> Path:
    return RAW_DIR / f"geoBoundaries-IND-{level}.meta.json"
