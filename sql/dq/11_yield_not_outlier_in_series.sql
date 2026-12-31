-- id: yield_not_outlier_in_series
-- dimension: plausibility
-- severity: warn
-- action: flag
-- rule: Within each district-season-crop series with at least 5 years, a year's log yield has a robust z-score of at most 3.5: 0.6745 * deviation from the median / MAD, or, where more than half the years are identical so MAD is 0, deviation / (1.2533 * mean absolute deviation).
-- rationale: Covers crops without an agronomic bound and catches local errors the bounds miss. Flagged, not excluded: a yield far below the district's usual level is exactly the drought or flood year an index insurance product must price, so removing it automatically would make the product look safer than it is. Log yields are used because yields are skewed; median and MAD are used because a single bad value would distort a mean and standard deviation. Series where most years repeat the same yield (MAD = 0, often a sign that a value was carried forward) use the mean absolute deviation instead, so their odd years are still scored.
WITH series AS (
    SELECT c._row_id, c.state_name, c.district_name, c.crop_year, c.season, c.crop_name,
           c.state_key, c.district_key, c.season_key, c.crop_key,
           ln(c.production / c.area_ha) AS log_yield
    FROM clean.crop_production AS c
    JOIN ref.crop AS r USING (crop_key)
    WHERE r.production_unit = 'tonnes' AND NOT r.is_aggregate
      AND c.area_ha > 0 AND c.production > 0
),
centred AS (
    SELECT *,
           median(log_yield) OVER w AS median_log_yield,
           count(*) OVER w AS n_years
    FROM series
    WINDOW w AS (PARTITION BY state_key, district_key, season_key, crop_key)
),
spread AS (
    SELECT *,
           median(abs(log_yield - median_log_yield)) OVER w AS mad,
           avg(abs(log_yield - median_log_yield))    OVER w AS mean_ad
    FROM centred
    WINDOW w AS (PARTITION BY state_key, district_key, season_key, crop_key)
),
scored AS (
    SELECT *,
           CASE
               WHEN mad > 0     THEN 0.6745 * (log_yield - median_log_yield) / mad
               WHEN mean_ad > 0 THEN (log_yield - median_log_yield) / (1.253314 * mean_ad)
           END AS robust_z     -- NULL only when every year is identical: nothing to flag
    FROM spread
)
SELECT _row_id, state_name, district_name, crop_year, season, crop_name,
       round(exp(log_yield), 3)        AS yield_t_per_ha,
       round(exp(median_log_yield), 3) AS series_median_t_per_ha,
       n_years,
       round(robust_z, 1)              AS robust_z,
       CASE WHEN mad > 0 THEN 'mad' ELSE 'mean_ad' END AS spread_measure
FROM scored
WHERE n_years >= 5
  AND abs(robust_z) > 3.5
