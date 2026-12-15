-- id: production_present
-- dimension: completeness
-- severity: warn
-- action: flag
-- rule: Production is reported and is a plain number (not empty, not text such as 'n/a', '1,000' or 'NaN').
-- rationale: Missing production is common (about 1.5% of rows) and spread over all years, so it does not signal a broken delivery. The rows are kept because the area is still valid, but their yield is left NULL. Treating missing as zero would read as total crop loss and trigger payouts. Values that do not parse are counted here too (the `problem` column says which), so a partner switching to thousands separators or text codes shows up in the report instead of silently becoming missing data.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name, area_ha,
       CASE WHEN production_unparsed THEN 'not_a_number' ELSE 'missing' END AS problem
FROM clean.crop_production
WHERE production IS NULL
