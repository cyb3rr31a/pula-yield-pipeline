-- id: year_coverage_complete
-- dimension: completeness
-- severity: warn
-- action: flag
-- rule: A crop year is reported by at least half as many states as the best-covered year.
-- rationale: 2015 has 562 rows from 2 states, against 33 states in the best years. Any national or cross-district statistic for such a year describes only those states. The rows are valid for their own districts, so they are flagged, not excluded.
WITH by_year AS (
    SELECT crop_year, count(DISTINCT state_key) AS n_states
    FROM clean.crop_production
    GROUP BY crop_year
)
SELECT c._row_id, c.state_name, c.district_name, c.crop_year, c.season, c.crop_name,
       y.n_states AS states_reporting_this_year,
       (SELECT max(n_states) FROM by_year) AS max_states_in_any_year
FROM clean.crop_production AS c
JOIN by_year AS y USING (crop_year)
WHERE y.n_states < 0.5 * (SELECT max(n_states) FROM by_year)
