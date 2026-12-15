-- id: whole_year_consistent_with_seasons
-- dimension: consistency
-- severity: warn
-- action: flag
-- rule: Where a district, crop and year is reported both as 'Whole Year' and by season, the Whole Year area equals the seasonal total (within 1 ha or 1%). Equal totals are handled by whole_year_not_sum_of_seasons; this check returns the overlaps that do not add up.
-- rationale: When the Whole Year row and the seasons overlap but do not add up, it is unclear whether they describe different plantings or a partial double count. Both rows stay in the series but are flagged so that any area total can be checked by hand.
WITH g AS (
    SELECT c.state_key, c.district_key, c.crop_year, c.crop_key,
           sum(c.area_ha) FILTER (WHERE s.is_whole_year)     AS whole_year_area_ha,
           sum(c.area_ha) FILTER (WHERE NOT s.is_whole_year) AS seasonal_area_ha
    FROM clean.crop_production AS c
    JOIN ref.season AS s USING (season_key)
    GROUP BY ALL
    HAVING bool_or(s.is_whole_year) AND bool_or(NOT s.is_whole_year)
)
SELECT c._row_id, c.state_name, c.district_name, c.crop_year, c.season, c.crop_name, c.area_ha,
       g.whole_year_area_ha, g.seasonal_area_ha
FROM clean.crop_production AS c
JOIN g USING (state_key, district_key, crop_year, crop_key)
WHERE abs(g.whole_year_area_ha - g.seasonal_area_ha) > greatest(1, 0.01 * g.seasonal_area_ha)
