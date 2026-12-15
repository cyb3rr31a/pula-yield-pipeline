# Data quality report: district crop production

Generated 2026-12-15 13:27 UTC by `uv run pula run` from `crop_production.csv` (sha256 `5b2637058ca4…`, 246,091 rows). Check definitions live in `sql/dq/`; evidence behind the thresholds is in `reports/profile.md`.

## Summary

All blocking checks passed. 246,091 rows were loaded; 225,449 (91.6%) are in the yield series used for pricing. No row was deleted: excluded rows stay in `mart.fact_crop_production` with a `yield_status` explaining why.

| # | check | dimension | severity | action | failing_rows | pct_of_rows | result |
|---|---|---|---|---|---|---|---|
| 1 | `key_columns_present` | completeness | block | exclude | 0 | 0.0% | pass |
| 2 | `natural_key_unique` | uniqueness | block | exclude | 0 | 0.0% | pass |
| 3 | `year_and_season_valid` | validity | block | exclude | 0 | 0.0% | pass |
| 4 | `production_present` | completeness | warn | flag | 3,730 | 1.5% | warn |
| 5 | `no_negative_values` | validity | warn | exclude | 0 | 0.0% | pass |
| 6 | `area_positive` | validity | warn | exclude | 0 | 0.0% | pass |
| 7 | `zero_production` | plausibility | warn | flag | 3,523 | 1.4% | warn |
| 8 | `production_in_tonnes` | consistency | warn | exclude | 12,180 | 4.9% | warn |
| 9 | `not_an_aggregate` | consistency | warn | exclude | 880 | 0.4% | warn |
| 10 | `yield_below_crop_maximum` | plausibility | warn | exclude | 639 | 0.3% | warn |
| 11 | `yield_not_outlier_in_series` | plausibility | warn | flag | 11,012 | 4.5% | warn |
| 12 | `whole_year_not_sum_of_seasons` | consistency | warn | exclude | 253 | 0.1% | warn |
| 13 | `whole_year_consistent_with_seasons` | consistency | warn | flag | 221 | 0.1% | warn |
| 14 | `year_coverage_complete` | completeness | warn | flag | 562 | 0.2% | warn |
| 15 | `series_has_no_gaps` | completeness | warn | flag | 17,970 | 7.3% | warn |
| 16 | `crop_area_within_land_area` | consistency | warn | flag | 10,921 | 4.4% | warn |


Severity: `block` stops the pipeline before the mart is built; `warn` records the problem and continues. Action: `fix` = corrected in the clean layer; `flag` = kept in the yield series, listed in `dq_flags`; `exclude` = kept in the fact table, left out of the yield series.

## Effect on the yield series

Each fact row gets the first reason that keeps it out of the series (structural reasons first, then DQ checks with action `exclude`). Rows excluded by a plausibility check keep their computed yield so it can be inspected.

| yield_status | rows | rows_with_a_yield_value |
|---|---|---|
| ok | 225,449 | 225,449 |
| non_tonne_unit | 11,743 | 0 |
| missing_production | 3,730 | 0 |
| zero_or_negative_production | 3,424 | 0 |
| aggregate_crop | 880 | 867 |
| yield_below_crop_maximum | 639 | 639 |
| whole_year_not_sum_of_seasons | 226 | 226 |

## Checks in detail

### 1. `key_columns_present`

- **Rule:** State, district, crop year, season and crop are all present (and the year parses as an integer).
- **Dimension / severity / action:** completeness / block / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 0
- **Decision and why:** Without every key column a row cannot be placed in a district-year-season-crop series, so it cannot enter the fact table. Blocks because a missing key column usually means a broken delivery, not a few bad rows.


### 2. `natural_key_unique`

- **Rule:** At most one row per state, district, crop year, season and crop (compared on normalised keys).
- **Dimension / severity / action:** uniqueness / block / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 0
- **Decision and why:** Duplicates would be summed or picked arbitrarily, either inflating or silently changing a yield. There is no safe automatic choice between two conflicting partner rows, so the load stops until the partner confirms which is right. Every row in a duplicate group is returned.


### 3. `year_and_season_valid`

- **Rule:** Crop year is within the delivery's stated range (1997-2015) and the season is one of the labels in ref.season.
- **Dimension / severity / action:** validity / block / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 0
- **Decision and why:** A year outside the contract range or an unknown season label points to a schema or coding change at the partner. Mapping it by guesswork could put production in the wrong season, so the load stops and the seed is extended deliberately.


### 4. `production_present`

- **Rule:** Production is reported and is a plain number (not empty, not text such as 'n/a', '1,000' or 'NaN').
- **Dimension / severity / action:** completeness / warn / flag (kept in the yield series, listed in `dq_flags`)
- **Failing rows:** 3,730
- **Decision and why:** Missing production is common (about 1.5% of rows) and spread over all years, so it does not signal a broken delivery. The rows are kept because the area is still valid, but their yield is left NULL. Treating missing as zero would read as total crop loss and trigger payouts. Values that do not parse are counted here too (the `problem` column says which), so a partner switching to thousands separators or text codes shows up in the report instead of silently becoming missing data.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | area_ha | problem |
|---|---|---|---|---|---|---|---|
| 47 | Andaman and Nicobar Islands | NICOBARS | 2005 | Whole Year | Arecanut | 795.670 | missing |
| 52 | Andaman and Nicobar Islands | NICOBARS | 2005 | Whole Year | Dry chillies | 17 | missing |
| 624 | Andhra Pradesh | ANANTAPUR | 2007 | Kharif | Moong(Green Gram) | 1,000 | missing |
| 631 | Andhra Pradesh | ANANTAPUR | 2007 | Rabi | Horse-gram | 1,000 | missing |
| 699 | Andhra Pradesh | ANANTAPUR | 2009 | Rabi | Rapeseed &Mustard | 8 | missing |


### 5. `no_negative_values`

- **Rule:** Area and production are not negative.
- **Dimension / severity / action:** validity / warn / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 0
- **Decision and why:** A negative area or production is physically impossible and has no safe correction (sign error, adjustment entry or typo all look the same). The row stays in the fact table for audit but is excluded from the yield series. Warn rather than block because one bad row should not stop a monthly load.


### 6. `area_positive`

- **Rule:** Area is present and greater than zero.
- **Dimension / severity / action:** validity / warn / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 0
- **Decision and why:** Yield divides by area, so a missing or zero area makes the yield undefined (or infinite when production is positive). Excluded from the yield series; the production value is kept for reference.


### 7. `zero_production`

- **Rule:** Production is not exactly zero when area is positive.
- **Dimension / severity / action:** plausibility / warn / flag (kept in the yield series, listed in `dq_flags`)
- **Failing rows:** 3,523
- **Decision and why:** The profile shows these zeros are mostly unreported values, not crop failure: 19 crops are zero in every row they appear, and zeros cluster in a few state-years (Madhya Pradesh, Tamil Nadu and Rajasthan in 2002-03). A zero yield would read as total loss and trigger payouts, so the yield is left NULL. The rows are flagged rather than deleted because some may be real failures (2002 was a drought year) and need partner confirmation.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | area_ha | production |
|---|---|---|---|---|---|---|---|
| 398 | Andhra Pradesh | ANANTAPUR | 2002 | Kharif | Soyabean | 51 | 0 |
| 425 | Andhra Pradesh | ANANTAPUR | 2002 | Whole Year | Cucumber | 18 | 0 |
| 429 | Andhra Pradesh | ANANTAPUR | 2002 | Whole Year | other fibres | 132 | 0 |
| 431 | Andhra Pradesh | ANANTAPUR | 2002 | Whole Year | Other Vegetables | 1,767 | 0 |
| 482 | Andhra Pradesh | ANANTAPUR | 2003 | Whole Year | Cucumber | 51 | 0 |


### 8. `production_in_tonnes`

- **Rule:** The crop's production unit (ref.crop) is tonnes, and the crop is listed in the seed.
- **Dimension / severity / action:** consistency / warn / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 12,180
- **Decision and why:** Coconut is reported in tonnes by some states and in nuts by others (state medians of 2-14 vs 3,700-11,300 per ha); cotton is in 170 kg bales and jute, mesta and sunn hemp in 180 kg bales, with inconsistent reporting between states. Converting would mean guessing each state's unit, so these crops are labelled with their unit and kept out of the t/ha series. Crops missing from the seed are treated the same way until someone reviews them.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | production_unit |
|---|---|---|---|---|---|---|
| 6 | Andaman and Nicobar Islands | NICOBARS | 2000 | Whole Year | Coconut | mixed_tonnes_or_nuts |
| 15 | Andaman and Nicobar Islands | NICOBARS | 2001 | Whole Year | Coconut | mixed_tonnes_or_nuts |
| 24 | Andaman and Nicobar Islands | NICOBARS | 2002 | Whole Year | Coconut | mixed_tonnes_or_nuts |
| 33 | Andaman and Nicobar Islands | NICOBARS | 2003 | Whole Year | Coconut | mixed_tonnes_or_nuts |
| 42 | Andaman and Nicobar Islands | NICOBARS | 2004 | Whole Year | Coconut | mixed_tonnes_or_nuts |


### 9. `not_an_aggregate`

- **Rule:** The crop is a real crop, not a total of other rows (Total foodgrain, Pulses total, Oilseeds total).
- **Dimension / severity / action:** consistency / warn / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 880
- **Decision and why:** Aggregate rows repeat area and production already reported under individual crops. Kept in the fact table for reconciliation, excluded from the yield series so nothing is counted twice.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | area_ha | production |
|---|---|---|---|---|---|---|---|
| 9,856 | Arunachal Pradesh | ANJAW | 2006 | Whole Year | Oilseeds total | 76 | 75 |
| 9,866 | Arunachal Pradesh | ANJAW | 2007 | Whole Year | Oilseeds total | 95 | 98 |
| 9,876 | Arunachal Pradesh | ANJAW | 2008 | Whole Year | Oilseeds total | 100 | 95 |
| 9,886 | Arunachal Pradesh | ANJAW | 2009 | Whole Year | Oilseeds total | 3,945 | 3,533 |
| 9,896 | Arunachal Pradesh | ANJAW | 2010 | Whole Year | Oilseeds total | 137 | 137 |


### 10. `yield_below_crop_maximum`

- **Rule:** Yield (t/ha) does not exceed the crop's agronomic upper bound in ref.crop (for example rice 10, wheat 8, sugarcane 200).
- **Dimension / severity / action:** plausibility / warn / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 639
- **Decision and why:** Values such as 223.7 t/ha for Kolhapur rice (1997) or 88,000 t/ha for Punjab sugarcane (2011) are data-entry or unit errors. One of them can move a district's long-run mean yield by orders of magnitude, so they are excluded rather than flagged. The bounds are deliberately generous so that genuine good years are never removed.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | area_ha | production | yield_t_per_ha | max_plausible_t_per_ha |
|---|---|---|---|---|---|---|---|---|---|
| 766 | Andhra Pradesh | ANANTAPUR | 2011 | Kharif | other oilseeds | 50 | 1,007 | 20.140 | 5 |
| 2,355 | Andhra Pradesh | EAST GODAVARI | 2011 | Kharif | other oilseeds | 7,595 | 130,102 | 17.130 | 5 |
| 2,372 | Andhra Pradesh | EAST GODAVARI | 2011 | Rabi | other oilseeds | 88 | 1,858 | 21.114 | 5 |
| 2,452 | Andhra Pradesh | EAST GODAVARI | 2013 | Kharif | other oilseeds | 8,648 | 281,707 | 32.575 | 5 |
| 2,509 | Andhra Pradesh | EAST GODAVARI | 2014 | Kharif | other oilseeds | 8,923 | 185,768 | 20.819 | 5 |


### 11. `yield_not_outlier_in_series`

- **Rule:** Within each district-season-crop series with at least 5 years, a year's log yield has a robust z-score of at most 3.5: 0.6745 * deviation from the median / MAD, or, where more than half the years are identical so MAD is 0, deviation / (1.2533 * mean absolute deviation).
- **Dimension / severity / action:** plausibility / warn / flag (kept in the yield series, listed in `dq_flags`)
- **Failing rows:** 11,012
- **Decision and why:** Covers crops without an agronomic bound and catches local errors the bounds miss. Flagged, not excluded: a yield far below the district's usual level is exactly the drought or flood year an index insurance product must price, so removing it automatically would make the product look safer than it is. Log yields are used because yields are skewed; median and MAD are used because a single bad value would distort a mean and standard deviation. Series where most years repeat the same yield (MAD = 0, often a sign that a value was carried forward) use the mean absolute deviation instead, so their odd years are still scored.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | yield_t_per_ha | series_median_t_per_ha | n_years | robust_z | spread_measure |
|---|---|---|---|---|---|---|---|---|---|---|
| 48 | Andaman and Nicobar Islands | NICOBARS | 2005 | Whole Year | Banana | 26.455 | 6 | 7 | 10.100 | mad |
| 49 | Andaman and Nicobar Islands | NICOBARS | 2005 | Whole Year | Black pepper | 0.002 | 0.187 | 5 | -21.100 | mad |
| 50 | Andaman and Nicobar Islands | NICOBARS | 2005 | Whole Year | Cashewnut | 0.124 | 0.267 | 7 | -6.100 | mad |
| 56 | Andaman and Nicobar Islands | NICOBARS | 2006 | Whole Year | Black pepper | 0.031 | 0.187 | 5 | -8.800 | mad |
| 136 | Andaman and Nicobar Islands | SOUTH ANDAMANS | 2002 | Whole Year | Dry chillies | 0.087 | 1.700 | 5 | -5.700 | mad |


### 12. `whole_year_not_sum_of_seasons`

- **Rule:** A 'Whole Year' row is not simply the total of the seasonal rows for the same district, crop and year (area within 1 ha or 1%).
- **Dimension / severity / action:** consistency / warn / exclude (kept in the fact table, left out of the yield series)
- **Failing rows:** 253
- **Decision and why:** In most overlapping cases the Whole Year row equals Kharif + Rabi exactly (e.g. Anantapur rice 2014: 22,658 + 6,553 = 29,211 ha). Keeping it would count the same hectares and tonnes twice in any area or production total, and add a spurious extra series. The seasonal rows carry more detail, so the Whole Year duplicate is excluded.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | whole_year_area_ha | seasonal_area_ha | n_seasonal_rows |
|---|---|---|---|---|---|---|---|---|
| 919 | Andhra Pradesh | ANANTAPUR | 2013 | Whole Year | Cashewnut | 9 | 9 | 1 |
| 920 | Andhra Pradesh | ANANTAPUR | 2013 | Whole Year | Castor seed | 11,447 | 11,447 | 2 |
| 922 | Andhra Pradesh | ANANTAPUR | 2013 | Whole Year | Coriander | 1,971 | 1,971 | 1 |
| 923 | Andhra Pradesh | ANANTAPUR | 2013 | Whole Year | Linseed | 7 | 7 | 1 |
| 925 | Andhra Pradesh | ANANTAPUR | 2013 | Whole Year | Safflower | 58 | 58 | 1 |


### 13. `whole_year_consistent_with_seasons`

- **Rule:** Where a district, crop and year is reported both as 'Whole Year' and by season, the Whole Year area equals the seasonal total (within 1 ha or 1%). Equal totals are handled by whole_year_not_sum_of_seasons; this check returns the overlaps that do not add up.
- **Dimension / severity / action:** consistency / warn / flag (kept in the yield series, listed in `dq_flags`)
- **Failing rows:** 221
- **Decision and why:** When the Whole Year row and the seasons overlap but do not add up, it is unclear whether they describe different plantings or a partial double count. Both rows stay in the series but are flagged so that any area total can be checked by hand.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | area_ha | whole_year_area_ha | seasonal_area_ha |
|---|---|---|---|---|---|---|---|---|
| 27,259 | Bihar | ARARIA | 2004 | Kharif | Dry ginger | 41 | 71 | 41 |
| 27,289 | Bihar | ARARIA | 2004 | Whole Year | Dry ginger | 71 | 71 | 41 |
| 39,013 | Bihar | PASHCHIM CHAMPARAN | 2004 | Kharif | Dry ginger | 85 | 83 | 85 |
| 39,038 | Bihar | PASHCHIM CHAMPARAN | 2004 | Whole Year | Dry ginger | 83 | 83 | 85 |
| 46,359 | Chhattisgarh | BALRAMPUR | 2013 | Kharif | Sugarcane | 44,097 | 365 | 44,097 |


### 14. `year_coverage_complete`

- **Rule:** A crop year is reported by at least half as many states as the best-covered year.
- **Dimension / severity / action:** completeness / warn / flag (kept in the yield series, listed in `dq_flags`)
- **Failing rows:** 562
- **Decision and why:** 2015 has 562 rows from 2 states, against 33 states in the best years. Any national or cross-district statistic for such a year describes only those states. The rows are valid for their own districts, so they are flagged, not excluded.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | states_reporting_this_year | max_states_in_any_year |
|---|---|---|---|---|---|---|---|
| 147,293 | Odisha | ANUGUL | 2015 | Autumn | Groundnut | 2 | 33 |
| 147,294 | Odisha | ANUGUL | 2015 | Autumn | Maize | 2 | 33 |
| 147,295 | Odisha | ANUGUL | 2015 | Autumn | Moong(Green Gram) | 2 | 33 |
| 147,296 | Odisha | ANUGUL | 2015 | Autumn | Ragi | 2 | 33 |
| 147,297 | Odisha | ANUGUL | 2015 | Autumn | Rice | 2 | 33 |


### 15. `series_has_no_gaps`

- **Rule:** Within a district-season-crop series, consecutive reported years are not more than one year apart. The first row after each gap is returned.
- **Dimension / severity / action:** completeness / warn / flag (kept in the yield series, listed in `dq_flags`)
- **Failing rows:** 17,970
- **Decision and why:** Gaps make a series look longer than it is and, for insurance, hide years that may have been bad. The row after the gap is flagged so pricing can see how many years really sit behind an average. Nothing is imputed.

Examples:

| _row_id | state_name | district_name | crop_year | season | crop_name | previous_year | missing_years |
|---|---|---|---|---|---|---|---|
| 21 | Andaman and Nicobar Islands | NICOBARS | 2002 | Whole Year | Banana | 2000 | 1 |
| 60 | Andaman and Nicobar Islands | NICOBARS | 2006 | Whole Year | Dry ginger | 2004 | 1 |
| 61 | Andaman and Nicobar Islands | NICOBARS | 2006 | Whole Year | Sugarcane | 2002 | 3 |
| 62 | Andaman and Nicobar Islands | NICOBARS | 2006 | Whole Year | Sweet potato | 2001 | 4 |
| 63 | Andaman and Nicobar Islands | NICOBARS | 2006 | Whole Year | Tapioca | 2000 | 5 |


### 16. `crop_area_within_land_area`

- **Rule:** For each district and year, the land under crops in the busiest season (largest season + Whole Year crops) is at most 1x the district's land area, and gross cropped area over all seasons is at most 2x. Land area comes from the matched 2021 polygons in an equal-area projection.
- **Dimension / severity / action:** consistency / warn / flag (kept in the yield series, listed in `dq_flags`)
- **Failing rows:** 10,921
- **Decision and why:** Cross-dataset check between crop statistics and boundaries. Failures have three causes (see geo_report.md): the district lost territory after 2015, so its 2021 polygon is too small; the district was split during 1997-2015, so its early years describe a larger area; or isolated state-years with inflated areas in the crop data. Yields are production / area from the crop data and are not changed by the first two, so rows are flagged, not excluded. The third group needs partner review.

Examples:

| state_name | district_name | crop_year | land_area_ha | peak_season_ha | peak_share | gross_share | issue | _row_id |
|---|---|---|---|---|---|---|---|---|
| Puducherry | MAHE | 2000 | 888 | 14,858 | 16.720 | 16.720 | peak_season_exceeds_land | 160,619 |
| Puducherry | MAHE | 1999 | 888 | 2,763 | 3.110 | 3.110 | peak_season_exceeds_land | 160,610 |
| Punjab | FIROZEPUR | 1997 | 204,179 | 621,600 | 3.040 | 4.290 | peak_season_exceeds_land | 161,993 |
| Telangana | MAHBUBNAGAR | 2000 | 284,060 | 828,335 | 2.920 | 3.460 | peak_season_exceeds_land | 193,135 |
| Telangana | MAHBUBNAGAR | 2013 | 284,060 | 735,868 | 2.590 | 3.370 | peak_season_exceeds_land | 193,634 |


## Checks considered and not added

- **Near-duplicate district names within a state** (Jaro-Winkler similarity of 0.88 or more). Tested on this delivery: every pair found was a real pair of districts (East/West Godavari, Medinipur East/West, 24 Paraganas North/South, Etah/Etawah). The check would only add noise. Name problems that matter surface instead when districts are matched to boundary polygons (Part C).
- **Same district name in two states** (6 names, e.g. AURANGABAD in Bihar and Maharashtra). These are genuinely different districts. The model handles them by keying districts on state + name, so no row needs a flag.

## The three issues that would most distort a yield series for insurance pricing

Area-yield index insurance pays when a district's yield falls below a trigger set from its history, so the premium depends on the mean and, above all, on the frequency and depth of low years. Errors that create fake low years, or that inflate the historical mean, distort the price most.

**1. Zeros that mean "not reported" (3,523 rows, 1.4%).** A zero production with positive area reads as a 100% crop loss, the most extreme claim year possible. The evidence says most are not real losses: 19 crops are zero in every row they appear in, and 2,281 of the zeros (64.7%) sit in just three states in 2002-03. Left in, they would add fake total-loss years, raise the expected payout and overprice the product in exactly those districts. Handling: the yield is set to NULL and the rows are flagged for partner confirmation, because some zeros may be genuine failures in the 2002 drought.

**2. Impossible values from data entry or unit slips (639 rows above a crop bound).** The worst is Cashewnut in Perambalur, Tamil Nadu (2008) at 9,801 t/ha, against a bound of 3. A single such value can multiply a district's long-run mean yield many times over. That puts every normal year far below the mean, so the trigger fires every year, or it inflates the variance and the premium with it. Handling: values above a generous agronomic bound are excluded. A further 11,012 rows are statistical outliers within their own series and are flagged but kept, because a real disaster year is exactly what the product must price. For example, several Nicobar Islands crops are extreme outliers in 2005, the year after the December 2004 tsunami; whether those are real losses or reporting problems needs the partner's answer, not an automatic deletion.

**3. The same crop reported in different units (12,180 rows outside the t/ha series).** State medians for coconut range from 5.5 to 11,336 per hectare, a factor of about 2,048: some states report tonnes and others report nuts. Cotton is published in 170 kg bales and jute and mesta in 180 kg bales, but states did not apply this consistently: jute's median ranges from 0.8 per hectare in Uttar Pradesh to 14.5 in West Bengal. Mixing units makes one state look many times more productive than its neighbour, and it breaks any series that crosses a change in reporting practice. Handling: these crops are labelled with their unit and kept out of the t/ha series rather than converted on a guess.

**Also considered:** 'Whole Year' rows that repeat the sum of the seasons (253 rows, now excluded). They double any area or production total, but they distort a yield ratio less, because the duplicate has the same ratio as its seasons. Boundary changes also break series: the land-area check (`crop_area_within_land_area`) found 15 districts split during 1997-2015 whose early years cover more land than their later years, and 402 district-years in total where crop area exceeds land area. See `reports/geo_report.md`.
