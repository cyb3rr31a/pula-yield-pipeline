from __future__ import annotations

import shutil

import duckdb
import pytest

from pula.clean import SEEDS_DIR, build_clean
from pula.ingest import load_raw_crop


@pytest.fixture
def cleaned(con, sample_csv):
    load_raw_crop(con, sample_csv)
    build_clean(con)
    return con


def _row(con, row_id):
    return con.execute(
        "SELECT * FROM clean.crop_production WHERE _row_id = ?", [row_id]
    ).df().iloc[0].to_dict()


def test_clean_keeps_every_raw_row(cleaned):
    assert cleaned.execute("SELECT count(*) FROM clean.crop_production").fetchone()[0] == 5


def test_types(cleaned):
    types = dict(cleaned.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'clean' AND table_name = 'crop_production'"
    ).fetchall())
    assert types["crop_year"] == "INTEGER"
    assert types["area_ha"] == "DOUBLE"
    assert types["production"] == "DOUBLE"


def test_text_is_tidied_and_seasons_standardised(cleaned):
    row = _row(cleaned, 2)  # Whole Year  / "Coconut "
    assert row["season"] == "Whole Year"
    assert row["crop_name"] == "Coconut"
    assert row["season_known"] and row["crop_known"]

    row = _row(cleaned, 5)  # "Jammu and Kashmir " with scientific notation numbers
    assert row["state_name"] == "Jammu and Kashmir"
    assert row["state_key"] == "JAMMU AND KASHMIR"
    assert row["season"] == "Kharif"
    assert row["area_ha"] == 9600.0
    assert row["production"] == 12000.0


def test_missing_production_is_null_not_unparsed(cleaned):
    row = _row(cleaned, 3)
    assert row["production"] is None or row["production"] != row["production"]  # None or NaN
    assert not row["production_unparsed"]


def test_bad_numbers_become_null_with_flag(con, sample_csv):
    with sample_csv.open("a", newline="") as fh:
        fh.write("Bihar,ARARIA,20O6,Monsoon,Maize,12 ha,n/a\n")
    load_raw_crop(con, sample_csv)
    build_clean(con)

    row = _row(con, 6)
    assert row["crop_year_unparsed"] and row["area_unparsed"] and row["production_unparsed"]
    assert not row["season_known"]
    assert row["season"] == "Monsoon"  # unknown labels are kept for the DQ report


@pytest.mark.parametrize(
    "year, area, production",
    [("2010.5", "0x10", "NaN"), ("10", "inf", "1e400"), (" 2010x", '"1,000"', "--5")],
)
def test_lenient_casts_are_rejected(con, sample_csv, year, area, production):
    with sample_csv.open("a", newline="") as fh:
        fh.write(f"Bihar,ARARIA,{year},Kharif,Maize,{area},{production}\n")
    load_raw_crop(con, sample_csv)
    build_clean(con)

    row = _row(con, 6)
    assert row["crop_year_unparsed"] and row["area_unparsed"] and row["production_unparsed"]


def test_valid_number_formats_still_parse(cleaned):
    assert _row(cleaned, 5)["area_ha"] == 9600.0      # "9.6E3"
    assert _row(cleaned, 3)["area_ha"] == 1500.5      # "1500.5"
    assert _row(cleaned, 1)["crop_year"] == 2000


def test_rebuild_is_identical(cleaned):
    query = "SELECT * FROM clean.crop_production ORDER BY _row_id"
    first = cleaned.execute(query).fetchall()
    build_clean(cleaned)
    assert cleaned.execute(query).fetchall() == first


def test_duplicate_crop_in_seed_is_rejected(cleaned, tmp_path):
    seeds = tmp_path / "seeds"
    shutil.copytree(SEEDS_DIR, seeds)
    with (seeds / "crop.csv").open("a", newline="") as fh:
        fh.write("RICE ,tonnes,false,,duplicate of Rice after normalisation\n")

    with pytest.raises(duckdb.ConstraintException):
        build_clean(cleaned, seeds_dir=seeds)
    # The failed rebuild rolled back: the previous clean table is still there.
    assert cleaned.execute("SELECT count(*) FROM clean.crop_production").fetchone()[0] == 5


def test_every_real_crop_has_a_seed_row():
    """Guards against a seed typo silently turning a crop 'unknown'."""
    import csv

    from pula.names import normalise_name

    with (SEEDS_DIR / "crop.csv").open(newline="", encoding="utf-8") as fh:
        keys = [normalise_name(r["crop_name"]) for r in csv.DictReader(fh)]
    assert len(keys) == len(set(keys)) == 124
