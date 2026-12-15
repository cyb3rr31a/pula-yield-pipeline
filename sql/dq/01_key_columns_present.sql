-- id: key_columns_present
-- dimension: completeness
-- severity: block
-- action: exclude
-- rule: State, district, crop year, season and crop are all present (and the year parses as an integer).
-- rationale: Without every key column a row cannot be placed in a district-year-season-crop series, so it cannot enter the fact table. Blocks because a missing key column usually means a broken delivery, not a few bad rows.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name
FROM clean.crop_production
WHERE state_key IS NULL
   OR district_key IS NULL
   OR crop_year IS NULL
   OR season_key IS NULL
   OR crop_key IS NULL
