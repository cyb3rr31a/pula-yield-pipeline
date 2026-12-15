# Pula district yield pipeline

Turns the India district crop statistics (1997–2015) and geoBoundaries district polygons into a historical yield series (tonnes per hectare) per district, crop, season and year, for pricing an area-yield index insurance product.

Work in progress. See [PLAN.md](PLAN.md) for the plan.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

1. Copy `.env.example` to `.env` and add your Kaggle credentials (Kaggle → Settings → API → Generate New Token). Without credentials, the pipeline prints instructions for downloading the CSV by hand.
2. Run the pipeline:

   ```powershell
   uv run pula run
   ```

   uv installs Python and the dependencies on first run. Source files go to `data/raw/` and the database to `data/pula.duckdb`. Neither is committed.

Run a subset of steps with `--steps`, for example `uv run pula run --steps fetch,ingest`. Add `--simplified` to use the smaller geoBoundaries files.

## The yield table

`mart.fact_crop_production` has one row per district, crop year, season and crop.

- **Primary key:** `(district_id, crop_year, season_id, crop_id)`, enforced by DuckDB. `district_id` identifies a district *within a state*, because six district names (for example AURANGABAD) exist in two states. `_row_id` is also unique and links each row back to the clean and raw layers.
- **Units:** `area_ha` is in hectares. `production` is in `production_unit`, which is tonnes for most crops and bales or nuts for a few (see `sql/seeds/crop.csv`).
- **Yield:** `yield_t_per_ha` is production ÷ area in **tonnes per hectare**. It is only filled when production is in tonnes and both values are positive.
- **Which rows to use:** `in_yield_series = true` marks rows fit for pricing. Every other row has a `yield_status` giving the reason, for example `missing_production`, `non_tonne_unit`, `aggregate_crop`, `zero_or_negative_production`, or the id of a DQ check with action `exclude`. `dq_flags` lists every check a row failed.

No rows are deleted: all 246,091 source rows are in the fact table. `mart.v_yield_series` shows only the usable rows, with names instead of ids.

## Districts and boundaries

The `geo` step matches every crop-data district to geoBoundaries ADM2 polygons (2021) and writes [`reports/geo_report.md`](reports/geo_report.md) and [`reports/unmatched_districts.csv`](reports/unmatched_districts.csv).

- Automatic matching (exact name, name without spaces, then fuzzy within the same state) places 606 of 652 districts (92.9%). Reviewed aliases in `sql/seeds/district_alias.csv` place the other 46, each with a reason: renames, districts that moved to Ladakh, two post-2015 splits mapped to their successor polygons, and one boundary-file error (Yanam).
- `unmatched_districts.csv` lists every district automatic matching could not place, why, how it was resolved and how to resolve that type of failure.
- Results are in `mart.district_geo_match` (one row per district and polygon) and `mart.boundary_district`.
- Land area per polygon is computed in an Albers equal-area projection centred on India (`config.EQUAL_AREA_CRS`) and checked against geodesic areas, geoBoundaries' own statistics and published state areas. The `crop_area_within_land_area` check compares each district-year's crop area with its land area and classifies failures by likely cause (`mart.district_area_issue`): splits during 1997-2015, territory lost after 2015, or crop-data errors.
- Rice yield 2010-2014: [`outputs/rice_yield_2010_2014.gpkg`](outputs/) (one feature per 2021 district polygon, with `rice_yield_t_ha`, `n_years`, `data_status` and the matched crop district; plus a `states` layer) and [`reports/rice_yield_map.png`](reports/rice_yield_map.png). Each year's yield is area-weighted across seasons, then averaged over the five years, using only rows in the yield series.
- Known limit: a name match is not a territory match. Districts split after 2015 usually kept their name, so the 2021 polygon can be smaller than the district the data describes (Telangana went from 10 districts to 33). The geo report quantifies this.

## Data quality checks

The results are written to [`reports/dq_report.md`](reports/dq_report.md) on every run, including runs that a blocking check stops. The report ends with the three issues that would most distort a yield series used for insurance pricing.

Each check is a SQL file in `sql/dq/`. A header in the file gives its rule, severity (`block` or `warn`), action (`fix`, `flag` or `exclude`) and rationale, and the query returns the failing rows. The `dq` step stores counts and example rows in `dq.check_results`, and the failing row IDs in `dq.row_flags`. If a `block` check fails, the results are still saved, the pipeline stops before any later step, and it exits with code 3.

| Exit code | Meaning |
|---|---|
| 0 | Success (warnings may still be logged) |
| 2 | A source file could not be fetched; the message says how to get it by hand |
| 3 | A blocking data quality check failed; see `dq.check_results` |
| 4 | A step was run without its inputs (for example `mart` before a passing `dq` run) |

## Tests

```powershell
uv run pytest
```

## Layers

The database follows the medallion pattern:

| Schema | Medallion | Contents |
|---|---|---|
| `raw` | Bronze | CSV as delivered, all text, plus lineage columns (`_row_id`, `_source_file`, `_source_sha256`, `_loaded_at`) |
| `ref` | — | Reference tables loaded from the seed CSVs in `sql/seeds/` (season labels, crop units, plausibility bounds) |
| `clean` | Silver | One row per raw row: typed, trimmed, names normalised into join keys, parse failures flagged |
| `mart` | Gold | Lookup tables (`dim_state`, `dim_district`, `dim_crop`, `dim_season`), `fact_crop_production`, and the `v_yield_series` view |
| `dq` | — | Data quality check results |
