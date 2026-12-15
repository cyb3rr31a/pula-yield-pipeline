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
| `mart` | Gold | Fact and lookup tables with enforced keys and yield |
| `dq` | — | Data quality check results |
