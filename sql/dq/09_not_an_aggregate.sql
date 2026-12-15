-- id: not_an_aggregate
-- dimension: consistency
-- severity: warn
-- action: exclude
-- rule: The crop is a real crop, not a total of other rows (Total foodgrain, Pulses total, Oilseeds total).
-- rationale: Aggregate rows repeat area and production already reported under individual crops. Kept in the fact table for reconciliation, excluded from the yield series so nothing is counted twice.
SELECT c._row_id, c.state_name, c.district_name, c.crop_year, c.season, c.crop_name, c.area_ha, c.production
FROM clean.crop_production AS c
JOIN ref.crop AS r USING (crop_key)
WHERE r.is_aggregate
