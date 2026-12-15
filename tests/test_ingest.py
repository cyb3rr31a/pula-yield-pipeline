from __future__ import annotations

import csv

import pytest

from pula.config import CROP_COLUMNS
from pula.ingest import DeliveryError, SchemaError, load_raw_crop


def _raw_rows(con):
    return con.execute(
        f"SELECT {', '.join(CROP_COLUMNS)} FROM raw.crop_production ORDER BY _row_id"
    ).fetchall()


def test_raw_load_keeps_values_unchanged(con, sample_csv):
    result = load_raw_crop(con, sample_csv)

    with sample_csv.open(newline="") as fh:
        expected = [
            tuple(value if value != "" else None for value in row)  # empty field -> NULL
            for row in list(csv.reader(fh))[1:]
        ]
    assert result.status == "loaded"
    assert result.rows == len(expected)
    # Trailing spaces, scientific notation and quoted values survive byte for byte.
    assert _raw_rows(con) == expected


def test_raw_columns_are_all_text(con, sample_csv):
    load_raw_crop(con, sample_csv)
    types = dict(con.execute("SELECT column_name, data_type FROM information_schema.columns "
                             "WHERE table_schema = 'raw' AND table_name = 'crop_production'").fetchall())
    assert all(types[c] == "VARCHAR" for c in CROP_COLUMNS)


def test_row_id_follows_file_order(con, sample_csv):
    load_raw_crop(con, sample_csv)
    first = con.execute("SELECT _row_id, District_Name, Crop FROM raw.crop_production ORDER BY _row_id LIMIT 1").fetchone()
    assert first == (1, "NICOBARS", "Arecanut")


def test_loading_same_file_twice_is_a_no_op(con, sample_csv):
    first = load_raw_crop(con, sample_csv)
    before = _raw_rows(con)
    second = load_raw_crop(con, sample_csv)

    assert second.status == "skipped"
    assert second.rows == first.rows
    assert _raw_rows(con) == before
    assert con.execute("SELECT count(*) FROM raw._load_log").fetchone()[0] == 1


def test_changed_file_replaces_raw_table(con, sample_csv):
    load_raw_crop(con, sample_csv)
    with sample_csv.open("a", newline="") as fh:
        fh.write("Bihar,ARARIA,2006,Kharif     ,Maize,10,20\n")

    result = load_raw_crop(con, sample_csv)
    assert result.status == "loaded"
    assert con.execute("SELECT count(*) FROM raw.crop_production").fetchone()[0] == 6


def test_header_only_file_is_refused_and_previous_load_kept(con, sample_csv, tmp_path):
    load_raw_crop(con, sample_csv)
    empty = tmp_path / "empty.csv"
    empty.write_text(",".join(CROP_COLUMNS) + "\n")

    with pytest.raises(DeliveryError, match="no data rows"):
        load_raw_crop(con, empty)
    assert con.execute("SELECT count(*) FROM raw.crop_production").fetchone()[0] == 5
    assert con.execute("SELECT count(*) FROM raw._load_log").fetchone()[0] == 1


def test_much_smaller_delivery_is_refused_unless_allowed(con, sample_csv, tmp_path):
    load_raw_crop(con, sample_csv)
    lines = sample_csv.read_text().splitlines()
    small = tmp_path / "small.csv"
    small.write_text("\n".join(lines[:3]) + "\n")  # header + 2 of 5 rows: a 60% drop

    with pytest.raises(DeliveryError, match="fewer than the previous load"):
        load_raw_crop(con, small)
    assert con.execute("SELECT count(*) FROM raw.crop_production").fetchone()[0] == 5

    assert load_raw_crop(con, small, allow_row_drop=True).rows == 2


def test_unexpected_columns_fail_and_leave_previous_load_intact(con, sample_csv, tmp_path):
    load_raw_crop(con, sample_csv)
    bad = tmp_path / "bad.csv"
    bad.write_text("State,District,Year\nBihar,ARARIA,2005\n")

    with pytest.raises(SchemaError):
        load_raw_crop(con, bad)
    assert con.execute("SELECT count(*) FROM raw.crop_production").fetchone()[0] == 5
