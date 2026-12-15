from __future__ import annotations

import duckdb
import pytest

from pula.clean import build_clean
from pula.dq import run_checks
from pula.ingest import load_raw_crop
from pula.mart import MartPreconditionError, build_mart

# Fixture rows (tests/fixtures/crop_sample.csv):
#   1 NICOBARS  2000 Kharif     Arecanut  1254 ha   2000 t        -> ok
#   2 NICOBARS  2000 Whole Year Coconut   18168 ha  65,100,000    -> non_tonne_unit
#   3 ANANTAPUR 1997 Rabi       Rice      1500.5 ha (missing)     -> missing_production
#   4 ARARIA    2005 Autumn     Maize     0 ha      12 t          -> zero_area
#   5 ANANTNAG  1998 Kharif     Rice      9600 ha   12000 t       -> ok (1.25 t/ha)


def _pipeline(con, csv_path, extra_rows: str = ""):
    if extra_rows:
        with csv_path.open("a", newline="") as fh:
            fh.write(extra_rows)
    load_raw_crop(con, csv_path)
    build_clean(con)
    run_checks(con)
    build_mart(con)


def _fact(con) -> dict[int, dict]:
    df = con.execute("SELECT * FROM mart.fact_crop_production ORDER BY _row_id").df()
    return {int(r["_row_id"]): r for r in df.to_dict(orient="records")}


@pytest.fixture
def built(con, sample_csv):
    _pipeline(con, sample_csv)
    return con


def test_one_fact_row_per_clean_row(built):
    assert built.execute("SELECT count(*) FROM mart.fact_crop_production").fetchone()[0] == 5


def test_yield_status_and_values(built):
    fact = _fact(built)
    assert {k: v["yield_status"] for k, v in fact.items()} == {
        1: "ok",
        2: "non_tonne_unit",
        3: "missing_production",
        4: "zero_area",
        5: "ok",
    }
    assert fact[1]["yield_t_per_ha"] == pytest.approx(2000 / 1254)
    assert fact[5]["yield_t_per_ha"] == pytest.approx(1.25)
    for row_id in (2, 3, 4):
        assert fact[row_id]["yield_t_per_ha"] != fact[row_id]["yield_t_per_ha"] or fact[row_id]["yield_t_per_ha"] is None
    assert fact[2]["production_unit"] == "mixed_tonnes_or_nuts"
    assert [k for k, v in fact.items() if v["in_yield_series"]] == [1, 5]


def test_dq_flags_carried_onto_fact(built):
    fact = _fact(built)
    assert list(fact[3]["dq_flags"]) == ["production_present"]
    assert list(fact[1]["dq_flags"]) == []


def test_primary_key_is_enforced(built):
    with pytest.raises(duckdb.ConstraintException):
        built.execute(
            "INSERT INTO mart.fact_crop_production "
            "SELECT district_id, crop_year, season_id, crop_id, 999, area_ha, production, production_unit, "
            "yield_t_per_ha, yield_status, in_yield_series, dq_flags "
            "FROM mart.fact_crop_production WHERE _row_id = 1"
        )


def test_yield_unit_is_documented_on_the_column(built):
    comment = built.execute(
        "SELECT comment FROM duckdb_columns() WHERE schema_name = 'mart' "
        "AND table_name = 'fact_crop_production' AND column_name = 'yield_t_per_ha'"
    ).fetchone()[0]
    assert "t/ha" in comment


def test_full_pipeline_twice_gives_identical_mart(con, sample_csv):
    _pipeline(con, sample_csv)
    tables = ["mart.dim_state", "mart.dim_district", "mart.dim_crop", "mart.dim_season", "mart.fact_crop_production"]
    first = {t: con.execute(f"SELECT * FROM {t} ORDER BY ALL").fetchall() for t in tables}
    _pipeline(con, sample_csv)
    assert {t: con.execute(f"SELECT * FROM {t} ORDER BY ALL").fetchall() for t in tables} == first


def test_exclude_flag_from_dq_removes_row_from_series(built):
    built.execute("INSERT INTO dq.row_flags VALUES ('some_exclude_check', 5, 'warn', 'exclude')")
    build_mart(built)

    row = _fact(built)[5]
    assert row["yield_status"] == "some_exclude_check"
    assert not row["in_yield_series"]
    assert row["yield_t_per_ha"] == pytest.approx(1.25)  # value kept for inspection


def test_aggregate_zero_production_and_unknown_crop(con, sample_csv):
    _pipeline(
        con,
        sample_csv,
        "Bihar,ARARIA,2005,Kharif,Total foodgrain,100,150\n"
        "Bihar,ARARIA,2005,Kharif,Maize,100,0\n"
        "Bihar,ARARIA,2005,Kharif,Quinoa,100,50\n",
    )
    fact = _fact(con)
    assert fact[6]["yield_status"] == "aggregate_crop"
    assert fact[7]["yield_status"] == "zero_or_negative_production"
    assert fact[7]["yield_t_per_ha"] != fact[7]["yield_t_per_ha"] or fact[7]["yield_t_per_ha"] is None
    assert fact[8]["yield_status"] == "non_tonne_unit"
    assert con.execute(
        "SELECT production_unit, in_seed FROM mart.dim_crop WHERE crop_key = 'QUINOA'"
    ).fetchone() == ("unknown", False)


def test_same_district_name_in_two_states_stays_separate(con, sample_csv):
    _pipeline(con, sample_csv, "Bihar,AURANGABAD,2005,Kharif,Maize,10,20\nMaharashtra,AURANGABAD,2005,Kharif,Maize,10,30\n")
    assert con.execute("SELECT count(*) FROM mart.dim_district WHERE district_key = 'AURANGABAD'").fetchone()[0] == 2
    assert con.execute(
        "SELECT count(DISTINCT district_id) FROM mart.fact_crop_production WHERE _row_id IN (6, 7)"
    ).fetchone()[0] == 2


def test_yield_view_contains_only_series_rows(built):
    rows = built.execute("SELECT _row_id, crop_name, yield_t_per_ha FROM mart.v_yield_series ORDER BY _row_id").fetchall()
    assert [r[0] for r in rows] == [1, 5]
    assert rows[1][1] == "Rice"


def test_mart_requires_a_passing_dq_run(con, sample_csv):
    load_raw_crop(con, sample_csv)
    build_clean(con)
    with pytest.raises(MartPreconditionError, match="Run the dq step"):
        build_mart(con)

    con.execute("CREATE TABLE dq.check_results AS SELECT 'x' AS check_id, 'block' AS severity, false AS passed")
    with pytest.raises(MartPreconditionError, match="Blocking"):
        build_mart(con)
