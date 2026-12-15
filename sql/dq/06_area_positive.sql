-- id: area_positive
-- dimension: validity
-- severity: warn
-- action: exclude
-- rule: Area is present and greater than zero.
-- rationale: Yield divides by area, so a missing or zero area makes the yield undefined (or infinite when production is positive). Excluded from the yield series; the production value is kept for reference.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name, area_ha, production
FROM clean.crop_production
WHERE area_ha IS NULL OR area_ha = 0
