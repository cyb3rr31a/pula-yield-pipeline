-- Average rice yield per crop district over {start}-{end}.
--
-- 1. Only rows in the yield series (in_yield_series): tonnes, positive area and
--    production, not above the crop bound, not a Whole Year duplicate.
-- 2. Annual yield = sum(production) / sum(area) over the seasons reported that
--    year, i.e. area-weighted across Kharif, Rabi, Autumn, Winter, Summer.
--    Averaging seasonal yields directly would give a 50 ha summer crop the same
--    weight as a 200,000 ha kharif crop.
-- 3. Period average = mean of the annual yields, so each year counts once,
--    which is how an area-yield index compares years.
-- Rows flagged as statistical outliers stay in (they may be real bad years);
-- the count is carried so the map can be read with that in mind.

CREATE OR REPLACE TABLE mart.rice_yield_district AS
WITH annual AS (
    SELECT f.district_id, f.crop_year,
           sum(f.production) AS production_t,
           sum(f.area_ha)    AS area_ha,
           count(*)          AS season_rows,
           bool_or(list_contains(f.dq_flags, 'yield_not_outlier_in_series')) AS has_outlier_flag
    FROM mart.fact_crop_production AS f
    JOIN mart.dim_crop AS c USING (crop_id)
    WHERE c.crop_key = 'RICE'
      AND f.in_yield_series
      AND f.crop_year BETWEEN {start} AND {end}
    GROUP BY 1, 2
)
SELECT district_id,
       avg(production_t / area_ha)                       AS rice_yield_t_ha,
       count(*)                                          AS n_years,
       min(production_t / area_ha)                       AS min_annual_yield_t_ha,
       max(production_t / area_ha)                       AS max_annual_yield_t_ha,
       avg(area_ha)                                      AS mean_rice_area_ha,
       string_agg(CAST(crop_year AS VARCHAR), ',' ORDER BY crop_year) AS years,
       count(*) FILTER (WHERE has_outlier_flag)          AS years_with_outlier_flag
FROM annual
GROUP BY 1;
