-- id: natural_key_unique
-- dimension: uniqueness
-- severity: block
-- action: exclude
-- rule: At most one row per state, district, crop year, season and crop (compared on normalised keys).
-- rationale: Duplicates would be summed or picked arbitrarily, either inflating or silently changing a yield. There is no safe automatic choice between two conflicting partner rows, so the load stops until the partner confirms which is right. Every row in a duplicate group is returned.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name, area_ha, production
FROM clean.crop_production
WHERE state_key IS NOT NULL AND district_key IS NOT NULL AND crop_year IS NOT NULL
  AND season_key IS NOT NULL AND crop_key IS NOT NULL
QUALIFY count(*) OVER (PARTITION BY state_key, district_key, crop_year, season_key, crop_key) > 1
