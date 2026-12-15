-- id: series_has_no_gaps
-- dimension: completeness
-- severity: warn
-- action: flag
-- rule: Within a district-season-crop series, consecutive reported years are not more than one year apart. The first row after each gap is returned.
-- rationale: Gaps make a series look longer than it is and, for insurance, hide years that may have been bad. The row after the gap is flagged so pricing can see how many years really sit behind an average. Nothing is imputed.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name, previous_year,
       crop_year - previous_year - 1 AS missing_years
FROM (
    SELECT *,
           lag(crop_year) OVER (
               PARTITION BY state_key, district_key, season_key, crop_key ORDER BY crop_year
           ) AS previous_year
    FROM clean.crop_production
)
WHERE previous_year IS NOT NULL AND crop_year - previous_year > 1
