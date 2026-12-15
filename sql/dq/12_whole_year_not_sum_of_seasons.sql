-- id: whole_year_not_sum_of_seasons
-- dimension: consistency
-- severity: warn
-- action: exclude
-- rule: A 'Whole Year' row is not simply the total of the seasonal rows for the same district, crop and year (area within 1 ha or 1%).
-- rationale: In most overlapping cases the Whole Year row equals Kharif + Rabi exactly (e.g. Anantapur rice 2014: 22,658 + 6,553 = 29,211 ha). Keeping it would count the same hectares and tonnes twice in any area or production total, and add a spurious extra series. The seasonal rows carry more detail, so the Whole Year duplicate is excluded.
WITH seasonal AS (
    SELECT c.state_key, c.district_key, c.crop_year, c.crop_key,
           sum(c.area_ha)  AS seasonal_area_ha,
           count(*)        AS n_seasonal_rows
    FROM clean.crop_production AS c
    JOIN ref.season AS s USING (season_key)
    WHERE NOT s.is_whole_year
    GROUP BY ALL
)
SELECT c._row_id, c.state_name, c.district_name, c.crop_year, c.season, c.crop_name,
       c.area_ha AS whole_year_area_ha, g.seasonal_area_ha, g.n_seasonal_rows
FROM clean.crop_production AS c
JOIN ref.season AS s USING (season_key)
JOIN seasonal AS g USING (state_key, district_key, crop_year, crop_key)
WHERE s.is_whole_year
  AND abs(c.area_ha - g.seasonal_area_ha) <= greatest(1, 0.01 * g.seasonal_area_ha)
