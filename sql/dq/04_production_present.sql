-- id: production_present
-- dimension: completeness
-- severity: warn
-- action: flag
-- rule: Production is reported (not empty).
-- rationale: Missing production is common (about 1.5% of rows) and spread over all years, so it does not signal a broken delivery. The rows are kept because the area is still valid, but their yield is left NULL. Treating missing as zero would read as total crop loss and trigger payouts.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name, area_ha
FROM clean.crop_production
WHERE production IS NULL
  AND NOT production_unparsed
