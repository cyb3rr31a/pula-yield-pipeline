-- id: year_and_season_valid
-- dimension: validity
-- severity: block
-- action: exclude
-- rule: Crop year is within the delivery's stated range (1997-2015) and the season is one of the labels in ref.season.
-- rationale: A year outside the contract range or an unknown season label points to a schema or coding change at the partner. Mapping it by guesswork could put production in the wrong season, so the load stops and the seed is extended deliberately.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name
FROM clean.crop_production
WHERE (crop_year IS NOT NULL AND crop_year NOT BETWEEN 1997 AND 2015)
   OR (season_key IS NOT NULL AND NOT season_known)
