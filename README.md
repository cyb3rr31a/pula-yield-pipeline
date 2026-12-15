# Pula district yield pipeline

Turns India's district crop statistics (1997–2015) and geoBoundaries district polygons into a historical yield series in tonnes per hectare, per district, crop, season and year, for pricing an area-yield index insurance product. It includes data quality checks, matching districts to boundaries, a land-area plausibility check, and a 2010–2014 rice yield layer and map.

## Run it

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/) and an internet connection. Developed on Windows with Python 3.12 (pinned in `.python-version`); there is no Windows-specific code.

1. **Kaggle credentials** (for the crop CSV). Copy `.env.example` to `.env` and fill in `KAGGLE_USERNAME` and `KAGGLE_API_TOKEN` (Kaggle → Settings → API → Generate New Token). Legacy tokens use `KAGGLE_KEY`; `~/.kaggle/kaggle.json` also works. Without credentials the pipeline stops with exit code 2 and prints how to download the file by hand into `data/raw/crop_production.csv`.
2. **Run:**

   ```bash
   uv run pula run
   ```

   On first run uv installs Python and the locked dependencies. The pipeline downloads the crop CSV (15 MB) and the geoBoundaries ADM1/ADM2 files (about 95 MB), builds `data/pula.duckdb`, and writes the reports and outputs below. A full run takes about a minute once the data is downloaded. `data/` is not committed.
3. **Tests:** `uv run pytest` (96 tests, about 30 s; they use small fixtures and do not need the real data).

Options: `--steps fetch,ingest,clean,dq,mart,geo,report` runs a subset (always in pipeline order); `--simplified` downloads geoBoundaries' simplified geometry instead of the full files (only applies when the files are not yet in `data/raw/`); `--force-fetch` re-downloads. `uv run pula profile` regenerates `reports/profile.md`.

| Exit code | Meaning |
|---|---|
| 0 | Success (warnings may still be logged) |
| 2 | A source file could not be fetched; the message says how to get it by hand |
| 3 | A blocking data quality check failed; `reports/dq_report.md` explains which |
| 4 | A step was run on missing or stale inputs (for example `geo` after `dq` was re-run but `mart` was not). The message says which steps to run |
| 5 | The crop CSV was refused: no data rows, or more than 20% fewer rows than the previous load (pass `--allow-row-drop` if intended). The previous raw load is kept |

## What it produces

| File | What it is |
|---|---|
| [`reports/dq_report.md`](reports/dq_report.md) | Every check: rule, severity, action, failing rows, examples and the reason for the decision. Ends with the three issues that would most distort a yield series for pricing |
| [`reports/geo_report.md`](reports/geo_report.md) | Match rate, how districts were matched, land-area validation, the crop-area plausibility check and the rice layer summary |
| [`reports/unmatched_districts.csv`](reports/unmatched_districts.csv) | Every district automatic matching could not place: reason, closest polygon, how it was resolved, how to resolve that type of failure |
| [`reports/rice_yield_map.png`](reports/rice_yield_map.png) | Map of average rice yield 2010–2014 |
| [`outputs/rice_yield_2010_2014.gpkg`](outputs/) | District layer (one feature per 2021 polygon) with rice yield, years of data and `data_status`, plus a `states` layer |
| [`reports/profile.md`](reports/profile.md) | Profile of the raw data, the evidence behind the cleaning and DQ decisions |
| [`DESIGN.md`](DESIGN.md) | Production design (Part D) |
| [`AI_USAGE.md`](AI_USAGE.md) | Where and how AI was used, and how its output was checked |

## How it works

```
fetch -> ingest -> clean -> dq -> mart -> geo -> report
```

The database (`data/pula.duckdb`) follows the medallion pattern; the schema names use the brief's wording:

| Schema | Medallion | Contents |
|---|---|---|
| `raw` | Bronze | CSV exactly as delivered (all text) plus lineage: `_row_id`, `_source_file`, `_source_sha256`, `_loaded_at` |
| `ref` | — | Reviewed decisions loaded from `sql/seeds/`: season labels, crop units and yield bounds |
| `clean` | Silver | One row per raw row: typed, trimmed, names normalised into join keys, parse failures flagged |
| `dq` | — | `check_results` (one row per check) and `row_flags` (which row failed which check) |
| `mart` | Gold | Lookup tables, `fact_crop_production`, `v_yield_series`, boundary matches, land areas, area checks, rice yield |

**The yield table, `mart.fact_crop_production`.** One row per district, crop year, season and crop.

- **Primary key:** `(district_id, crop_year, season_id, crop_id)`, enforced by DuckDB. A district is identified within its state, because six district names (for example AURANGABAD) exist in two states.
- **Yield:** `yield_t_per_ha` is production ÷ area in **t/ha**. It is filled only when production is in tonnes and both values are positive. `area_ha` is in hectares, and `production` is in `production_unit`, which is bales or nuts for a few crops.
- **Which rows to use:** `in_yield_series = true` marks rows fit for pricing (225,449 of 246,091). Every other row keeps a `yield_status` saying why it was left out. `dq_flags` lists every check a row failed.
- **Nothing is deleted.** `mart.v_yield_series` shows the usable rows with names instead of ids.

**Idempotency.** The raw load is skipped if the file's checksum hasn't changed. Every later layer is rebuilt from the layer below inside a transaction. Running the pipeline twice gives identical tables, GeoPackage and reports (apart from the timestamp line in each report).

**Running steps on their own.** `meta.step_state` records which layers are current. Re-running a step marks every later step stale. A step refuses to run on stale inputs, with exit code 4. The DQ report leaves out sections whose layer is stale, so `--steps dq,report` never mixes new check results with an old mart.

**Data quality.** 16 checks. Each is a SQL file in `sql/dq/` with its rule, severity, action and rationale in a header. The crop-area check needs polygons, so it is the 16th and runs in the geo step. A failing `block` check stops the pipeline with exit code 3, after writing the report.

**Geospatial.** Districts are matched to polygons within their state: exact name, then name without spaces, then fuzzy matching, then reviewed aliases in `sql/seeds/district_alias.csv`. Land area is computed in an Albers equal-area projection centred on India. See `geo_report.md` for the results.

**Code layout.** The pipeline code is the `pula` Python package under `src/` (standard src layout; `pyproject.toml` installs it so `uv run pula` works).

```
src/pula/       pipeline code (cli, fetch, ingest, clean, dq, mart, geo, area, rice, report)
sql/            raw, ref, clean, dq, mart and geo SQL; sql/seeds/ holds the reviewed decisions
tests/          pytest tests and a 5-row fixture CSV
reports/        generated reports and the map
outputs/        generated GeoPackage
```

## Assumptions

- Area is in hectares and production in tonnes unless the crop seed says otherwise (data.gov.in's description). Coconut, cotton, jute, mesta and sunn hemp are not in tonnes or not consistently, so they are labelled and kept out of the t/ha series rather than converted.
- Production of exactly 0 with positive area is treated as *not reported*, not as crop failure. The yield is left empty and the row is flagged for confirmation with the partner.
- A Whole Year row whose area equals the sum of that district-crop-year's seasonal rows is a duplicate total, so it is excluded.
- Statistical outlier years are flagged but kept, because a real bad year is what an index product must price. Yields above a generous agronomic bound are excluded as errors.
- Boundaries are the 2021 geoBoundaries snapshot. A crop district split after 2015 maps to all its successor polygons only when no successor kept its name; otherwise the name match stands and the lost territory is reported.
- The official state areas used to validate land area are recalled Census 2011 values (see `AI_USAGE.md`).

## Time spent

Approximate wall-clock time, from the commit history (work was done with an AI agent; see `AI_USAGE.md`):

| Part | Time | Notes |
|---|---|---|
| Planning | ~25 min | Reading the brief, choosing the stack, writing `PLAN.md` |
| A: ingest and model | ~1 h 25 min | Includes profiling the raw data (~25 min), which drove the cleaning and DQ decisions |
| B: data quality | ~45 min | 15 checks, report generator |
| C: geospatial | ~1 h 15 min | Matching (~30 min), land area and plausibility check (~30 min), rice layer and map (~15 min) |
| D: design and docs | ~10 min | `DESIGN.md`, README, `AI_USAGE.md`, clean-checkout run |
| **Total** | **~4 h** | Around the 4-hour guide |

## What I would do next

1. **Key districts on LGD codes instead of names.** This removes most of the alias seed, and an LGD parent-child crosswalk would let successor polygons be dissolved back into their 2015 parents. That fixes the split and lost-territory findings in `geo_report.md`.
2. **Use boundaries from the data period** (Census 2011 districts) for the area check and the map.
3. **Rebuild the series of districts split during 1997–2015**, so their early and late years cover the same territory, or start them at the split.
4. **Confirm the flagged items with the partner:** the clustered zero-production state-years, state-years with inflated areas (Madhya Pradesh 2009, Odisha 2012, Mahe), and rice yields below 0.5 t/ha.
5. **Add a release table and a diff against the previous release**, as in `DESIGN.md`, plus a Dockerfile and a Dagster job wrapping the existing steps.
6. **Replace the recalled reference areas** with values taken from the Census tables.
7. **Harden the remaining edge cases** a code review found but I left as known limits:
   - Downloads and the GeoPackage aren't written atomically. An interrupted fetch can leave a file that looks complete, and a GeoPackage open in QGIS on Windows blocks the rewrite.
   - Surrogate ids are renumbered on each build (`DESIGN.md` describes a persistent key map).
   - A few report sentences name specific districts or states and would need rewording for a different delivery.
   - There are no tests for the download step or the end-to-end geo step.
