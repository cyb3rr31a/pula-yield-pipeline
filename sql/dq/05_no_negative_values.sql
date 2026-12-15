-- id: no_negative_values
-- dimension: validity
-- severity: warn
-- action: exclude
-- rule: Area and production are not negative.
-- rationale: A negative area or production is physically impossible and has no safe correction (sign error, adjustment entry or typo all look the same). The row stays in the fact table for audit but is excluded from the yield series. Warn rather than block because one bad row should not stop a monthly load.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name, area_ha, production
FROM clean.crop_production
WHERE area_ha < 0 OR production < 0
