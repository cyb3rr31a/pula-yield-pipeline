# Production design

How this pipeline would run when new crop data arrives every month from several partners and countries, and the pricing team reads the output. Sized for a small data team: a handful of partners, gigabytes not terabytes, monthly not streaming.

```mermaid
flowchart LR
  subgraph Partners
    P1[Ministry / statistics<br/>CSV, Excel]
    P2[Field surveys<br/>ODK / KoboToolbox API]
    P3[Boundaries<br/>geoBoundaries, LGD]
  end
  P1 & P2 & P3 --> L[Landing<br/>s3://pula-data/landing/]
  L --> G1{Contract checks<br/>schema, columns, row count}
  G1 -- fail --> Q[(Quarantine<br/>+ alert partner owner)]
  G1 -- pass --> B[(Bronze: raw, immutable<br/>partner/country/delivery/sha256)]
  B --> S[(Silver: clean Parquet<br/>typed, normalised, flagged)]
  S --> G2{DQ checks<br/>block / warn}
  G2 -- block --> Q
  G2 -- pass --> GO[(Gold: fact + dims<br/>+ yield series, versioned)]
  GO --> G3{Publish checks<br/>diff vs last release}
  G3 -- needs review --> R[Data owner<br/>approves]
  R --> PUB
  G3 -- ok --> PUB[(Serving: RDS PostgreSQL + PostGIS<br/>pricing.yield_series, release table)]
  PUB --> Pricing[Pricing / claims / reporting]
  O[Dagster on EC2<br/>schedules, partitions, lineage] -. orchestrates .-> L & B & S & GO & PUB
  O -. alerts .-> Slack[Slack / email]
```

## Orchestration and scheduling

**Dagster (open source) on one EC2 instance, with its metadata in the same RDS PostgreSQL.** Each layer is a Dagster *asset*, partitioned by `partner × country × delivery month`. This fits the problem better than plain cron:

- Partitions make reruns and backfills a first-class operation ("rebuild Kenya, partner X, March") instead of hand-written scripts.
- Dagster *asset checks* map one-to-one onto the SQL checks in `sql/dq/`; a blocking check stops downstream assets automatically.
- Lineage and run history show which delivery produced which published number, which pricing needs for audit.

A sensor watches the landing bucket so a delivery starts processing when it arrives; a monthly schedule catches partners who never send anything (a missing delivery is itself an alert). The current `pula run --steps ...` CLI maps directly onto these assets, so the code moves over unchanged. If Pula already runs Airflow (or MWAA), the same design works with one DAG per partner and `TaskGroup`s per layer; plain cron on EC2 is the fallback for a single partner but gives no backfill, lineage or retry handling.

## Reruns, backfills, late and corrected data

- **Every step is idempotent** (already true here): a layer is rebuilt from the layer below for a partition, inside one transaction, so running it twice gives the same result.
- **Bronze is append-only and content-addressed.** A delivery is stored under `partner/country/delivery_date/sha256/`. Re-sending the same file is a no-op (the checksum is already there, as in `raw._load_log` today). A corrected file is a *new version*, never an overwrite.
- **Late or corrected data** triggers a rebuild of the affected partitions only, then a new release. Silver and gold keep the delivery version on every row, so the previous numbers can always be reproduced.
- **Backfills** (a rule change, a new alias, a new DQ check) re-materialise a partition range from bronze. Because pricing pins a release (below), a backfill never changes a number someone is already using without them choosing to move.
- **Stable keys.** Surrogate ids are kept in a persistent key map (natural key -> id) instead of being renumbered on each build, and districts are keyed on official codes (LGD in India, national codes elsewhere) as soon as a partner supplies them, so renames and splits stop breaking joins.

## Where the quality checks sit, and what happens when one fails

| Gate | Checks | On failure |
|---|---|---|
| Landing -> bronze | File contract: expected columns and types, non-empty, plausible row count vs last delivery | Delivery quarantined, partner owner alerted, nothing downstream runs |
| Silver -> gold | The `sql/dq/` checks: `block` (keys, uniqueness, valid codes) and `warn` (zeros, units, outliers, double counts) | `block`: partition quarantined, the previous release stays live. `warn`: rows flagged or excluded as today, counts recorded |
| Gold -> publish | Cross-dataset checks (crop area vs land area) and a **diff against the last release**: districts added or lost, share of rows newly excluded, district yields that moved more than a threshold | Release held for a data owner to approve or reject; pricing keeps reading the previous release |

Check results are stored per run (as `dq.check_results` is now), so trends are visible: a warning that jumps from 1% to 10% of rows is itself an alert.

## Storage layers and cloud layout (AWS)

| Layer | Where | Format |
|---|---|---|
| Landing | `s3://pula-data/landing/<partner>/` (partners get write-only access) | As delivered |
| Bronze | `s3://pula-data/bronze/<dataset>/partner=/country=/delivery=/` | As delivered + manifest (sha256, rows, received time); object lock, versioning on |
| Silver / Gold | `s3://pula-data/silver/`, `s3://pula-data/gold/` | Parquet / GeoParquet, partitioned by country and year; Glue catalog so analysts can query with Athena |
| Serving | RDS PostgreSQL + PostGIS (private subnet) | `pricing.yield_series`, `pricing.district_boundary`, `pricing.release` |

DuckDB stays the engine inside each job (it reads and writes Parquet on S3 directly), so the laptop pipeline and production use the same SQL. PostgreSQL/PostGIS is the serving layer because the pricing team and their tools query it concurrently and it matches the team's existing stack. Secrets (partner API tokens, database passwords) live in AWS Secrets Manager, never in code.

**Rough cost drivers** (us-east-1 list prices, order of magnitude):

- **RDS PostgreSQL:** the main fixed cost. A `db.t4g.medium` with 100 GB of storage is roughly USD 60-80 a month, or about double with Multi-AZ.
- **EC2 for Dagster:** a `t3.large` is roughly USD 60 a month. This could be cut by running jobs on ECS Fargate and paying per run.
- **S3:** a few GB to tens of GB of data costs a few dollars a month. Request costs are negligible at monthly cadence.
- **Athena:** about USD 5 per TB scanned, which is cents at this size if tables are partitioned.
- **Engineer time:** the real cost is alias seeds, partner follow-ups and reviewing releases, not infrastructure.

## Monitoring, alerting, and how consumers learn something changed

- **Run health:** Dagster run failures, retries and duration; a freshness check per partner ("no delivery for country X this month").
- **Data health:** per-run row counts, match rate to boundaries, share of rows in the yield series, and every DQ check's failing-row count, charted over time.
- **Alerts:** Slack or email to the dataset owner for any blocking failure, missing delivery or held release. Warnings go into a weekly digest instead of paging anyone.
- **Consumers:**
  - Every publish writes a row to `pricing.release` (release id, deliveries included, rule and seed versions, row counts) and a short generated changelog. The changelog lists districts added or removed, yields that moved by more than X%, and new exclusions, in the style of `dq_report.md`.
  - Pricing pins a release id in their models. A new release is announced in the pricing channel with its changelog, and they move to it deliberately.
  - `pricing.yield_series` keeps the `dq_flags` and `data_status` columns, so a consumer can see why a value is missing without asking.
