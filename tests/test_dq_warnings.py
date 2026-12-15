"""One test per warning check: a seeded bad row is caught, and exclusions reach the fact table."""

from __future__ import annotations

import pytest

from pula.clean import build_clean
from pula.dq import run_checks
from pula.ingest import load_raw_crop
from pula.mart import build_mart

# The fixture has rows 1-5; appended rows start at _row_id 6.


def _run(con, csv_path, extra_rows: str):
    with csv_path.open("a", newline="") as fh:
        fh.write(extra_rows)
    load_raw_crop(con, csv_path)
    build_clean(con)
    run_checks(con)
    build_mart(con)


def _flagged(con, check_id) -> list[int]:
    return [r[0] for r in con.execute(
        "SELECT _row_id FROM dq.row_flags WHERE check_id = ? ORDER BY _row_id", [check_id]
    ).fetchall()]


def _status(con, row_id) -> str:
    return con.execute(
        "SELECT yield_status FROM mart.fact_crop_production WHERE _row_id = ?", [row_id]
    ).fetchone()[0]


def _series(state, district, crop, season, years_and_values) -> str:
    return "".join(f"{state},{district},{y},{season},{crop},{a},{p}\n" for y, a, p in years_and_values)


@pytest.mark.parametrize(
    "rows, check_id, expected",
    [
        ("Bihar,ARARIA,2005,Kharif,Maize,-10,20\n", "no_negative_values", [6]),
        ("Bihar,ARARIA,2005,Kharif,Maize,10,0\n", "zero_production", [6]),
        ("Bihar,ARARIA,2005,Kharif,Total foodgrain,10,20\n", "not_an_aggregate", [6]),
        ("Bihar,ARARIA,2005,Kharif,Quinoa,10,20\n", "production_in_tonnes", [2, 6]),  # row 2 is Coconut
    ],
)
def test_simple_warning_checks(con, sample_csv, rows, check_id, expected):
    _run(con, sample_csv, rows)
    assert _flagged(con, check_id) == expected


def test_area_zero_is_caught(con, sample_csv):
    _run(con, sample_csv, "")
    assert _flagged(con, "area_positive") == [4]  # fixture row 4 has area 0


def test_yield_above_crop_bound_is_excluded_from_series(con, sample_csv):
    _run(con, sample_csv, "Bihar,ARARIA,2005,Kharif,Rice,10,500\n")  # 50 t/ha, bound 10
    assert _flagged(con, "yield_below_crop_maximum") == [6]
    assert _status(con, 6) == "yield_below_crop_maximum"


def test_whole_year_equal_to_sum_of_seasons_is_excluded(con, sample_csv):
    _run(con, sample_csv,
         "Bihar,ARARIA,2005,Kharif,Rice,10,20\n"
         "Bihar,ARARIA,2005,Rabi,Rice,5,10\n"
         "Bihar,ARARIA,2005,Whole Year,Rice,15,30\n")
    assert _flagged(con, "whole_year_not_sum_of_seasons") == [8]
    assert _status(con, 8) == "whole_year_not_sum_of_seasons"
    assert _status(con, 6) == "ok" and _status(con, 7) == "ok"
    assert _flagged(con, "whole_year_consistent_with_seasons") == []


def test_whole_year_overlapping_but_not_summing_is_flagged(con, sample_csv):
    _run(con, sample_csv,
         "Bihar,ARARIA,2005,Kharif,Rice,10,20\n"
         "Bihar,ARARIA,2005,Whole Year,Rice,50,100\n")
    assert _flagged(con, "whole_year_consistent_with_seasons") == [6, 7]
    assert _status(con, 7) == "ok"  # flagged, not excluded


def test_outlier_within_series_is_flagged_not_excluded(con, sample_csv):
    years = [(2000 + i, 100, 200 + i) for i in range(6)] + [(2006, 100, 2000)]  # ~2 t/ha, then 20 t/ha
    _run(con, sample_csv, _series("Bihar", "ARARIA", "Garlic", "Rabi", years))
    assert _flagged(con, "yield_not_outlier_in_series") == [12]
    assert _status(con, 12) == "ok"


def test_outlier_in_series_with_repeated_values_is_still_scored(con, sample_csv):
    # Four identical years make MAD = 0; the odd year must still be flagged.
    years = [(2000 + i, 100, 200) for i in range(4)] + [(2004, 100, 210), (2005, 100, 2000)]
    _run(con, sample_csv, _series("Bihar", "ARARIA", "Garlic", "Rabi", years))
    assert _flagged(con, "yield_not_outlier_in_series") == [11]


def test_unparseable_production_is_counted(con, sample_csv):
    _run(con, sample_csv, 'Bihar,ARARIA,2005,Kharif,Maize,10,"1,000"\n')
    assert _flagged(con, "production_present") == [3, 6]  # row 3 is empty, row 6 is text
    examples = con.execute(
        "SELECT examples_json FROM dq.check_results WHERE check_id = 'production_present'"
    ).fetchone()[0]
    assert "not_a_number" in examples


def test_short_series_is_not_scored_for_outliers(con, sample_csv):
    years = [(2000, 100, 200), (2001, 100, 210), (2002, 100, 205), (2003, 100, 2000)]
    _run(con, sample_csv, _series("Bihar", "ARARIA", "Garlic", "Rabi", years))
    assert _flagged(con, "yield_not_outlier_in_series") == []


def test_gap_in_series_flags_first_row_after_gap(con, sample_csv):
    years = [(2001, 10, 20), (2002, 10, 20), (2005, 10, 20)]
    _run(con, sample_csv, _series("Bihar", "ARARIA", "Maize", "Kharif", years))
    assert _flagged(con, "series_has_no_gaps") == [8]


def test_thinly_reported_year_is_flagged(con, sample_csv):
    # 2001 is reported by 4 states; every fixture year has 1 state (< half of 4).
    rows = "".join(f"{s},X,2001,Kharif,Maize,10,20\n" for s in ("Bihar", "Assam", "Goa", "Kerala"))
    _run(con, sample_csv, rows)
    assert _flagged(con, "year_coverage_complete") == [1, 2, 3, 4, 5]
