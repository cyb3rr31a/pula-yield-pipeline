-- id: yield_below_crop_maximum
-- dimension: plausibility
-- severity: warn
-- action: exclude
-- rule: Yield (t/ha) does not exceed the crop's agronomic upper bound in ref.crop (for example rice 10, wheat 8, sugarcane 200).
-- rationale: Values such as 223.7 t/ha for Kolhapur rice (1997) or 88,000 t/ha for Punjab sugarcane (2011) are data-entry or unit errors. One of them can move a district's long-run mean yield by orders of magnitude, so they are excluded rather than flagged. The bounds are deliberately generous so that genuine good years are never removed.
SELECT c._row_id, c.state_name, c.district_name, c.crop_year, c.season, c.crop_name, c.area_ha, c.production,
       round(c.production / c.area_ha, 3) AS yield_t_per_ha,
       r.max_plausible_t_per_ha
FROM clean.crop_production AS c
JOIN ref.crop AS r USING (crop_key)
WHERE r.production_unit = 'tonnes'
  AND r.max_plausible_t_per_ha IS NOT NULL
  AND c.area_ha > 0 AND c.production > 0
  AND c.production / c.area_ha > r.max_plausible_t_per_ha
