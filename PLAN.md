# Implementation Plan: Pula District Yield Pipeline

## Problem statement

Build a laptop-runnable pipeline that turns the Kaggle India crop CSV and the geoBoundaries district polygons into a trustworthy yield series (tonnes per hectare) for each district, crop, season and year. It must include quality checks, a geospatial join and area check, a rice-yield map, and a production design write-up. The time budget is about 4 hours, and reviewers read the commit history.

## Requirements

- **Stack:** Python with uv and `pyproject.toml`, DuckDB as one file at `data/pula.duckdb`, GeoPandas, and pytest.
- **One command** runs everything: `uv run pula run`.
- **Data fetch:**
  - Crop CSV through the Kaggle API, using `KAGGLE_USERNAME`/`KAGGLE_KEY` from `.env` or `~/.kaggle/kaggle.json`. If neither exists, the script prints manual-download instructions and stops.
  - Boundaries through the geoBoundaries API.
  - Raw files are never committed. `data/` and `.env` are in `.gitignore`, and `.env.example` holds placeholder values only.
- **Layers (medallion pattern):** `raw` (bronze), `clean` (silver), `mart` (gold). The primary key is enforced. Runs are idempotent.
- **DQ checks:** at least 8, each with a rule, severity (block or warn), failing-row count, example rows, and a fix, flag or exclude decision. Output goes to `reports/dq_report.md`.
- **Geo outputs:**
  - match rate and `reports/unmatched_districts.csv`;
  - land area in hectares from an equal-area projection;
  - a crop-area plausibility check;
  - `outputs/rice_yield_2010_2014.gpkg` and `reports/rice_yield_map.png`.
- **Documents:** `README.md` (setup, time per part, assumptions, next steps), `DESIGN.md` (two pages or less, with a diagram), `AI_USAGE.md`.
- **Git:** the user sets up the repo and commits at the end of each task.
- **Units:** handling of non-tonne crops is decided after profiling (checkpoint in Task 2).

## Background

- The geoBoundaries ADM2 file is a 2021 snapshot with 736 districts. The crop data covers 1997–2015. Many mismatches will be districts that were split or renamed after the data was collected, Telangana (split from Andhra Pradesh in 2014) being one example. These are different from spelling differences and need a different fix.
- geoBoundaries ADM2 features have only `shapeName`, `shapeID` and `shapeGroup`, with no parent state. Each district polygon gets a state spatially: a point inside the polygon is tested against the ADM1 state polygons. Names are then matched within each state, so that two districts with the same name in different states don't match each other.
- Area in degrees is meaningless. Reproject to Asia South Albers Equal Area Conic (ESRI:102028) before computing hectares.
- Summed crop area can legitimately be larger than land area. Land is cropped in both Kharif and Rabi, and "Whole Year" rows can overlap with seasonal rows. The plausibility check must take this into account.
- Issues that public knowledge suggests are likely, but which are not yet verified:
  - Coconut production is recorded in number of nuts, not tonnes.
  - `Season` values have trailing spaces.
  - A few thousand rows have no `Production` value.
  - Some rows have `Area` = 0.
  - "Whole Year" rows may overlap with Kharif/Rabi rows.

## Layers (medallion mapping)

| Schema | Medallion | Contents |
|---|---|---|
| `raw` | Bronze | CSV as delivered, all VARCHAR, plus lineage columns (`_row_id`, `_source_file`, `_sha256`, `_loaded_at`) |
| `clean` | Silver | Typed, trimmed, normalised rows with DQ flags |
| `mart` | Gold | `fact_crop_production`, lookup tables, geo match table, rice yield layer |
| `dq` | — | Check results (rule, severity, fail count, examples) |

The schema names follow the assignment's wording ("raw layer", "clean layer"). The README and `DESIGN.md` state the medallion mapping.

## Proposed solution

```mermaid
flowchart LR
  K[Kaggle CSV] --> F[fetch]
  G[geoBoundaries API<br/>ADM1/ADM2] --> F
  F --> R[(raw.crop_production<br/>all VARCHAR + lineage)]
  R --> C[(clean.crop_production<br/>typed, trimmed, normalised)]
  C --> DQ{DQ checks<br/>block / warn}
  DQ -- block fails --> X[stop, non-zero exit]
  DQ -- pass --> M[(mart: dim_state, dim_district,<br/>dim_crop, dim_season,<br/>fact_crop_production PK)]
  M --> GEO[geo match + area<br/>Albers equal-area]
  G --> GEO
  GEO --> O1[unmatched_districts.csv]
  GEO --> O2[rice_yield gpkg + png]
  DQ --> O3[dq_report.md]
```

- **Fact table:** `mart.fact_crop_production` has the columns `district_id, crop_year, season, crop_id, area_ha, production, production_unit, yield_t_per_ha, dq_flags`.
  - Primary key: `(district_id, crop_year, season, crop_id)`.
  - `yield_t_per_ha` is NULL unless area > 0, production is present and the unit is tonnes.
- **Decisions in code:** crop units, name aliases and plausibility thresholds live in seed CSVs under `sql/seeds/`.
- **Idempotency:** each run rebuilds the clean and mart layers from raw in one transaction (`CREATE OR REPLACE` plus `INSERT` with the primary key in place). Raw is replaced only when the source file's checksum changes. A test runs the pipeline twice and compares row counts and table hashes.
- **DQ framework:** each check is a SQL query that returns the failing rows, plus metadata (id, dimension, rule, severity, action). Results go to `dq.check_results` and are rendered to markdown. A failing blocking check ends the pipeline with a non-zero exit code.
- **SQL portability:** SQL in `sql/*.sql` is kept Postgres-compatible where practical, to match Pula's PostgreSQL/PostGIS stack.

## Task breakdown

### Task 0: Save this plan
- Write `PLAN.md`. **Done.**

### Task 1: Project skeleton, fetch and raw load
- **Objective:** one command downloads the data and loads it unchanged into DuckDB.
- **Guidance:**
  - Create `pyproject.toml` with uv. Dependencies: duckdb, pandas, geopandas, pyogrio, shapely, matplotlib, rapidfuzz, kaggle, requests, typer, python-dotenv; pytest as a dev dependency.
  - Create the folders `src/pula/`, `sql/`, `tests/`, `reports/`, `outputs/`.
  - Create `.gitignore` (excluding `data/`, `.env`, `.venv/`) and `.env.example`.
  - Write `src/pula/fetch.py`:
    - Crop CSV: Kaggle API with credentials from `.env` or `kaggle.json`. Otherwise print the manual steps (target `data/raw/crop_production.csv`) and exit.
    - Boundaries: call `https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/` and `.../ADM2/`, then download from `gjDownloadURL`. A `--simplified` flag switches to the simplified files.
    - Skip files that are already present.
  - Write `src/pula/ingest.py`: `read_csv(all_varchar=true)` into `raw.crop_production` with lineage columns. Replace the table only if the checksum changed.
  - Add a CLI `pula run` with step flags (`--steps fetch,ingest,...`).
- **Tests:** the raw load keeps the row count and exact cell values on a small fixture CSV, and loading twice gives the same row count.
- **Demo:** `uv run pula run --steps fetch,ingest` produces `raw.crop_production` with 246,091 rows. Commit.

### Task 2: Data profiling and unit decision (checkpoint)
- **Objective:** look at the real data before building any rules.
- **Guidance:** `src/pula/profile.py` writes `reports/profile.md` with:
  - row counts and nulls per column;
  - distinct `Season` and `Crop` values with counts;
  - year range and number of states and districts;
  - zero and negative area or production;
  - per-crop production/area percentiles, which expose non-tonne units;
  - duplicate natural keys after trimming;
  - districts that appear under more than one state;
  - how often "Whole Year" rows overlap with Kharif/Rabi rows.
- **Checkpoint:** review `profile.md` together and settle the crop unit seed: which crops are in tonnes, which are not, and whether to exclude or convert each one. Set the plausibility thresholds.
- **Demo:** `uv run pula profile` writes the report. Commit.

### Task 3: Clean layer
- **Objective:** typed, tidy data with every transformation in code.
- **Guidance:** `sql/clean/crop_production.sql`:
  - trims whitespace and collapses repeated spaces;
  - uppercases names into normalised key columns, keeping a display name;
  - converts `Crop_Year` to integer and Area/Production to DOUBLE with `TRY_CAST`;
  - standardises Season labels;
  - keeps `_row_id` for lineage.
  - Name normalisation (removing punctuation and the word "district") is a shared Python/SQL macro, because Task 7 needs it too.
- **Tests:** the normaliser handles edge cases such as `"Kharif     "`, mixed case and double spaces. `TRY_CAST` turns bad numbers into NULL instead of crashing.
- **Demo:** `clean.crop_production` has correct types and clean Season values. Commit.

### Task 4: Model with enforced keys, yield and idempotency
- **Objective:** lookup tables and a fact table with an enforced primary key and a yield column.
- **Guidance:**
  - `sql/mart/*.sql` builds `dim_state`, `dim_district` (unique on state and district), `dim_crop` (joined to the unit seed, with an `in_yield_series` flag) and `dim_season`.
  - `fact_crop_production` has a `PRIMARY KEY`. If the source has duplicate natural keys, resolve them by the rule chosen in Task 2 and log it.
  - Add `yield_t_per_ha`, with the unit documented in a table comment and the README.
  - The whole rebuild runs in one transaction.
- **Tests:**
  - Inserting a duplicate key raises an error.
  - Yield is NULL when area is 0 or production is NULL.
  - Two runs give identical counts and hashes.
- **Demo:** run `uv run pula run` twice and show the same fact row count and hash. Commit.

### Task 5: DQ framework with the first checks
- **Objective:** a reusable check runner wired into the pipeline before the mart build.
- **Guidance:** `src/pula/dq.py` plus `sql/dq/*.sql`. Each check file has metadata in a header and a SELECT that returns failing rows. The runner stores the count and 5 example rows in `dq.check_results`, and stops the run on any failing blocking check. Start with:
  1. Key columns not null (block).
  2. Natural key unique in clean (block).
  3. Crop year within 1997–2015 and Season in the allowed set (block).
  4. Production missing (warn, flag; rows kept, no yield).
- **Tests:** each check catches a seeded bad row in a fixture, and a blocking failure gives a non-zero exit code.
- **Demo:** the pipeline prints a check summary, and a broken fixture stops the load. Commit.

### Task 6: The remaining DQ checks and dq_report.md
- **Objective:** full coverage and the written report.
- **Guidance:** add these checks:
  5. Negative area or production (warn, exclude).
  6. Area = 0 with production > 0 (warn, exclude from yield).
  7. Non-tonne unit crops (warn, exclude or convert per Task 2).
  8. Yield above the crop-specific plausible maximum (warn, flag).
  9. Year-over-year outlier within each district-crop-season series, using a robust z-score based on the median absolute deviation (warn, flag).
  10. "Whole Year" rows overlapping with seasonal rows for the same district, crop and year (warn, flag as double-count risk).
  11. Near-duplicate district names, or the same district under two states (warn).
  12. Gaps in the year series per district-crop-season (warn, informational).

  `src/pula/report.py` renders `reports/dq_report.md`: a checks table, examples, and the fix/flag/exclude decision with reasons, ending with **the 3 issues that most distort an insurance yield series** and why. The fact table's `dq_flags` column records each row's flags.
- **Tests:** one fixture test per new check.
- **Demo:** `reports/dq_report.md` is generated from a full run. Commit.

### Task 7: Geo boundaries and district matching
- **Objective:** attach each crop district to an ADM2 polygon and report the matches honestly.
- **Guidance:** `src/pula/geo.py`:
  - Load ADM1 and ADM2 and repair invalid geometries with `make_valid`.
  - Give each ADM2 polygon a state through a `representative_point` within ADM1.
  - Match state names first, using a state alias seed (e.g. Orissa→Odisha).
  - Match districts within each state in this order: exact normalised name, alias seed, then rapidfuzz above a threshold (scores recorded).
  - Write `mart.district_geo_match` with `match_method`, `score` and `shapeID`.
  - Write `reports/unmatched_districts.csv` with `state, district, reason, suggested_resolution`. Reasons: `state_not_matched`, `split_or_new_after_2015`, `renamed`, `below_fuzzy_threshold`, `ambiguous_multiple_candidates`.
  - Report the match rate by district count and by share of area/production, and add it to the DQ report.
- **Tests:** normalisation and matching on a small hand-made set, including two same-named districts in different states.
- **Demo:** the match rate is printed and the unmatched CSV is populated with reasons. Commit.

### Task 8: Land area and crop-area plausibility
- **Objective:** correct hectares and a careful plausibility check.
- **Guidance:**
  - Reproject to ESRI:102028 and compute `area_ha` (m² ÷ 10,000).
  - Check the total against India's published area (about 328.7 million ha) and spot-check a few districts.
  - For each matched district and year, compute:
    - the largest single-season cropped area divided by land area;
    - the total cropped area divided by land area (can exceed 1 when land is cropped twice).
  - Flag districts where a single season exceeds land area, or where total cropped area is more than three times land area. Add this as a cross-dataset DQ check and write up the findings, including the effect of district splits on the denominator.
- **Tests:** a known 1 km × 1 km square comes out at 100 ha after reprojection.
- **Demo:** the plausibility section appears in the DQ report. Commit.

### Task 9: Rice yield layer and map
- **Objective:** the Part C export.
- **Guidance:**
  - Average `yield_t_per_ha` for Rice in 2010–2014 per matched polygon, using non-excluded rows only.
  - When several crop-data districts map to one polygon, use an area-weighted average (sum of production ÷ sum of area).
  - Include `n_years` and `n_seasons` per district.
  - Write `outputs/rice_yield_2010_2014.gpkg` and `reports/rice_yield_map.png` (matplotlib choropleth, unmatched or no-data districts in grey, state outlines, legend in t/ha).
- **Demo:** open the GeoPackage in QGIS or GeoPandas and view the PNG. Commit.

### Task 10: DESIGN.md, README, AI_USAGE and a final clean-checkout run
- **Objective:** submission-ready.
- **Guidance:**
  - `DESIGN.md` is two pages or less with a mermaid diagram (renders on GitHub). It covers:
    - **Orchestration:** Dagster or Airflow, which suit monthly multi-partner feeds with partitions per country, partner and month; cron on EC2 as the minimum version.
    - **Reruns and backfills:** partitioned and idempotent, keyed by partition. Late or corrected data arrives as versioned raw drops.
    - **DQ placement:** schema checks at raw-to-clean, blocking checks before publishing. A blocking failure quarantines the partition; warnings publish with flags.
    - **Storage:** S3 bronze (immutable), silver and gold Parquet, serving in Postgres/PostGIS on RDS. DuckDB is the laptop equivalent.
    - **Rough cost drivers:** RDS instance hours, S3 storage and requests, compute.
    - **Monitoring and alerting:** Slack/email alerts, a DQ dashboard, a changelog and a dataset version table for consumers.
    - **Partner inputs:** ODK/KoboToolbox feeds.
  - `README.md`: setup with uv, Kaggle credentials, one command, time per part, assumptions, next steps, medallion mapping.
  - `AI_USAGE.md`: for each part, the tool, what was asked, what was kept or changed, and how it was checked. Filled in as we go.
  - Optional: a `Dockerfile`.
  - Last: delete `data/`, follow the README from scratch and run `uv run pytest`.
- **Demo:** a fresh clone runs end to end with one command. Final commit.

## Timing

| Part | Tasks | Budget |
|---|---|---|
| A: Ingest and model | 1–4 | ~75 min |
| B: Data quality | 5–6 | ~60 min |
| C: Geospatial | 7–9 | ~60 min |
| D: Design and docs | 10 | ~40 min |

If time runs short, checks 11–12 and the Dockerfile are dropped first. This will be recorded in the README.
