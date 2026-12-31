# AI usage

> Draft written with the agent. Sentences that say "I" describe checks the candidate did; edit any that are not accurate before submitting.

**Tool:** Kiro (an AI coding agent in the Kiro IDE), used throughout. It planned the work with me, wrote the code, SQL, tests and report generators, ran them against the real data and drafted the documents. I set the direction, made the decisions listed below, reviewed the outputs and made the commits.

The agent generated most of the code, so the useful question is how its output was checked. In short:
- Every transformation has a test (96 tests).
- Every number in the reports is computed from the database when the report is generated, not typed in.
- Every written conclusion was compared with the numbers it describes, and several were rewritten after that comparison (listed below).

## Planning and scope

- **Asked:** turn the brief into a task plan (`PLAN.md`), and compare DuckDB with PostgreSQL/PostGIS.
- **Kept:** DuckDB for a one-command laptop run, with Postgres/PostGIS as the production serving layer in `DESIGN.md`. I chose the `raw/clean/mart` schema names to match the brief's wording.
- **Changed:** I decided the unit, zero, Whole Year and aggregate-crop rules only after looking at the data profile, rather than accepting the agent's assumptions up front.

## Part A: ingest and model

- **Asked:** a raw loader that keeps every value as text with lineage columns, a clean layer, lookup tables, a fact table with an enforced key, yield, and idempotent reruns.
- **Problems found and fixed:**
  - The installed `kaggle` 2.2.5 package imports `six` without declaring it. The first real download failed, so I added the dependency.
  - DuckDB temp-table rowids don't start at 0. A test (`test_row_id_follows_file_order`) caught the wrong `_row_id` before any real data was loaded.
  - A `DROP VIEW x IF EXISTS` syntax error and a deprecated `->` lambda were caught by running the code.
- **How checked:**
  - Tests compare the raw load cell by cell with the CSV, including trailing spaces and scientific notation.
  - Tests confirm that a duplicate key insert fails and that two full runs give identical tables.
  - On the real data: 246,091 rows in every layer and the same table fingerprint across two runs.

## Part B: data quality

- **Asked:** profile the raw data first, then write SQL checks with severity, action and rationale, and generate `dq_report.md`.
- **Kept:** the profile-first approach. The profile found the mixed coconut units, cotton and jute in bales, clustered zeros, Whole Year rows that equal the sum of their seasons, and aggregate rows.
- **Changed:**
  - The first run showed 7 crops with no yield bound whose maximums were up to 24,500 times their median. I added bounds for 9 seed rows (those 7 plus the two cashewnut variants) and recorded the evidence in each row's note.
  - I dropped a proposed fuzzy near-duplicate district check after the agent tested it and every pair it found was two real districts (East/West Godavari, Etah/Etawah).
  - I asked for the Nicobar 2005 outliers to be described as an observation about the year after the 2004 tsunami, not as a claim that the tsunami caused them.
- **How checked:** each check has a test with a seeded bad row. The CLI is tested to exit with code 3 when a blocking check fails and to still write the report.

## Part C: geospatial

- **Asked:** match districts to polygons, report the match rate and the failures, compute land area, run a plausibility check, and export the rice layer and map.
- **Matching:**
  - The agent ran automatic matching with no aliases first, which matched 92.9%. It then proposed aliases for the 46 failures after listing the polygons no district had claimed.
  - I reviewed every alias in `sql/seeds/district_alias.csv` against those lists, and checked all 39 fuzzy matches by eye (they're listed in `geo_report.md`).
  - Found along the way: Yanam (Puducherry) is assigned to Andhra Pradesh in the boundary files, and Ladakh has a polygon named "DATA NOT AVAILABLE".
- **Projection:**
  - The plan said ESRI:102028. A check showed it is centred on 125°E, which is South-East Asia, so I switched to an Albers projection centred on India.
  - Both projections were compared with exact geodesic areas (differences of 0.0058% and 0.0007%) and with the geoBoundaries API's own mean district area (+0.09%).
- **Reference areas:** the official state areas in `sql/seeds/reference_state_area.csv` are Census 2011 figures the agent recalled, not values it looked up. They agree with the computed areas within 0.3% for 9 of 11 states, but **they should be confirmed against the Census tables before anyone relies on them.**
- **Plausibility write-up rewritten after checking it against the data:**
  - The first draft said failures were "far more often" in states with new districts. The real rates are 14.8% against 9.3%.
  - It also named urban districts that don't appear among the failures at all.
  - The year-by-year pattern showed three distinct causes (splits during the data period, territory lost after 2015, and state-year area errors), and the report now classifies failures by these causes automatically.
- **Rice section rewritten after checking:**
  - Single-year districts were removed from the rankings.
  - The claim that "Punjab and Haryana should lead" was removed, because Haryana isn't in the top group.
  - The claim that the lowest yields come from small rice areas was removed, because Osmanabad averages almost 12,000 ha.
- **How checked:**
  - Tests confirm a 1 km² square comes out at 100 ha, that areas stay correct far from the projection centre, and that degrees are rejected as areas.
  - Other tests cover the peak-season logic and area-weighted yields, and two runs produce identical GeoPackages.
  - I inspected the map by eye: irrigated Punjab, Tamil Nadu and coastal Andhra Pradesh lead, and grey areas match the data coverage.

## Part D: production design

- **Asked:** draft `DESIGN.md` against the brief's five questions, for Pula's stack (Python, PostgreSQL/PostGIS, EC2).
- **Kept or changed:** Dagster with partitioned assets, Postgres/PostGIS for serving, and a release table pinned by pricing. *[Edit this line with any changes you made.]*
- **How checked:** the cost figures are order-of-magnitude list prices and are labelled that way in the document. They were not checked against an AWS quote.

## Code review

- **Asked:** a separate review agent, with no memory of how the code was written, to review the whole repository for unhandled edge cases. It confirmed each finding by reading the code, running read-only queries against the database or running small scripts.
- **Fixed**, each with tests, on the `dev` branch:
  - A header-only or truncated CSV used to replace the raw table. It is now refused (exit code 5).
  - Two aliases could claim one polygon, or an alias could take another district's exact match, and that district would disappear from the outputs without warning. Both cases now fail loudly.
  - Re-running one step (for example `--steps dq`) left later layers built from old inputs. Steps now record their state, refuse stale inputs (exit code 4), and the report leaves out stale sections.
  - The outlier check skipped 456 series where most years repeat the same yield. It now scores them, which flags 238 more rows.
  - Unparseable production values weren't counted by any check. They are now part of `production_present`.
  - `TRY_CAST` accepted `2010.5` as year 2011, `0x10` as 16, and `NaN`/`inf` as numbers. These are now flagged as unparsed.
  - The SQL and Python name normalisers disagreed on non-ASCII punctuation such as an en dash.
  - The land-area check could count a duplicate Whole Year row twice.
  - The geo report wrongly said the "DATA NOT AVAILABLE" polygon is left out of the layer.
- **Deferred** (listed under "What I would do next" in the README): atomic downloads and GeoPackage writes, persistent surrogate ids, and report sentences that name specific districts.

## Not done with AI

Most of the design decisions were made by me
