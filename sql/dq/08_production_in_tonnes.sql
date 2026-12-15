-- id: production_in_tonnes
-- dimension: consistency
-- severity: warn
-- action: exclude
-- rule: The crop's production unit (ref.crop) is tonnes, and the crop is listed in the seed.
-- rationale: Coconut is reported in tonnes by some states and in nuts by others (state medians of 2-14 vs 3,700-11,300 per ha); cotton is in 170 kg bales and jute, mesta and sunn hemp in 180 kg bales, with inconsistent reporting between states. Converting would mean guessing each state's unit, so these crops are labelled with their unit and kept out of the t/ha series. Crops missing from the seed are treated the same way until someone reviews them.
SELECT c._row_id, c.state_name, c.district_name, c.crop_year, c.season, c.crop_name,
       coalesce(r.production_unit, 'not in seed') AS production_unit
FROM clean.crop_production AS c
LEFT JOIN ref.crop AS r USING (crop_key)
WHERE r.crop_key IS NULL OR r.production_unit <> 'tonnes'
