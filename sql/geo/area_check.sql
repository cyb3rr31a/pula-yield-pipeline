-- Crop area vs land area, per district and crop year, and per state and crop year.
-- Inputs: mart.fact_crop_production, mart.district_geo_match, mart.boundary_district (land_area_ha filled).
--
-- Which crop rows count: every row with a positive area except aggregates
-- (Total foodgrain etc.) and 'Whole Year' rows that repeat the sum of the
-- seasons. Non-tonne crops (cotton, jute, coconut) are included: their area is
-- still in hectares.
--
-- Two measures:
--   gross_cropped_ha  sum over all seasons. Land cropped twice counts twice, so
--                     this may exceed land area; above twice the land it cannot
--                     be explained by double cropping.
--   peak_season_ha    the largest single season plus all Whole Year crops
--                     (sugarcane, banana etc. occupy the land in every season).
--                     Using the largest season, not the sum of overlapping season
--                     labels (Kharif vs Autumn/Winter), makes this a lower bound
--                     on land in use at one time, so exceeding the land area is
--                     a genuine contradiction.
-- Parameters {max_peak} and {max_gross} come from src/pula/config.py.

CREATE OR REPLACE TABLE mart.district_area_check AS
WITH land AS (
    SELECT m.district_id, sum(b.land_area_ha) AS land_area_ha, count(*) AS n_polygons
    FROM mart.district_geo_match AS m
    JOIN mart.boundary_district AS b USING (shape_id)
    GROUP BY 1
),
by_season AS (
    -- Use the crop and the DQ flag directly, not yield_status: yield_status records only the
    -- first reason a row is out of the yield series, so a duplicate Whole Year row that is also
    -- missing production (or not in tonnes) would otherwise be counted twice.
    SELECT f.district_id, f.crop_year, s.is_whole_year, s.season, sum(f.area_ha) AS area_ha
    FROM mart.fact_crop_production AS f
    JOIN mart.dim_season AS s USING (season_id)
    JOIN mart.dim_crop   AS k USING (crop_id)
    WHERE f.area_ha > 0
      AND NOT k.is_aggregate
      AND NOT list_contains(f.dq_flags, 'whole_year_not_sum_of_seasons')
    GROUP BY ALL
),
district_year AS (
    SELECT district_id, crop_year,
           sum(area_ha)                                             AS gross_cropped_ha,
           coalesce(sum(area_ha) FILTER (WHERE is_whole_year), 0)   AS whole_year_ha,
           coalesce(max(area_ha) FILTER (WHERE NOT is_whole_year), 0) AS largest_season_ha
    FROM by_season
    GROUP BY ALL
)
SELECT
    y.district_id,
    y.crop_year,
    l.land_area_ha,
    l.n_polygons,
    y.gross_cropped_ha,
    y.largest_season_ha + y.whole_year_ha                AS peak_season_ha,
    y.gross_cropped_ha / l.land_area_ha                  AS gross_share,
    (y.largest_season_ha + y.whole_year_ha) / l.land_area_ha AS peak_share,
    CASE
        WHEN (y.largest_season_ha + y.whole_year_ha) / l.land_area_ha > {max_peak} THEN 'peak_season_exceeds_land'
        WHEN y.gross_cropped_ha / l.land_area_ha > {max_gross}                     THEN 'gross_area_exceeds_limit'
    END AS issue
FROM district_year AS y
JOIN land AS l USING (district_id);

-- State level. Splits inside a state do not change the state's land area, so a
-- district that only fails because its 2021 polygon is smaller than its
-- 1997-2015 territory will pass here. State land = polygons matched to the
-- state's districts + unmatched polygons in the state's main boundary state
-- (the districts created after 2015).
CREATE OR REPLACE TABLE mart.state_area_check AS
WITH district_state AS (
    SELECT d.district_id, d.state_id FROM mart.dim_district AS d
),
claimed AS (
    SELECT ds.state_id, m.shape_id, b.boundary_state, b.land_area_ha
    FROM mart.district_geo_match AS m
    JOIN district_state AS ds USING (district_id)
    JOIN mart.boundary_district AS b USING (shape_id)
),
main_state AS (
    SELECT state_id, mode(boundary_state) AS boundary_state FROM claimed GROUP BY 1
),
unclaimed AS (
    SELECT b.boundary_state, b.land_area_ha
    FROM mart.boundary_district AS b
    WHERE b.shape_id NOT IN (SELECT shape_id FROM mart.district_geo_match)
),
state_land AS (
    SELECT ms.state_id, ms.boundary_state,
           (SELECT sum(land_area_ha) FROM claimed c WHERE c.state_id = ms.state_id)
           + coalesce((SELECT sum(land_area_ha) FROM unclaimed u WHERE u.boundary_state = ms.boundary_state), 0)
               AS land_area_ha
    FROM main_state AS ms
)
SELECT
    ds.state_id,
    a.crop_year,
    sl.land_area_ha,
    sum(a.gross_cropped_ha)                     AS gross_cropped_ha,
    sum(a.peak_season_ha)                       AS peak_season_ha,
    sum(a.gross_cropped_ha) / sl.land_area_ha   AS gross_share,
    sum(a.peak_season_ha) / sl.land_area_ha     AS peak_share,
    count(*)                                    AS districts_reporting
FROM mart.district_area_check AS a
JOIN district_state AS ds USING (district_id)
JOIN state_land AS sl USING (state_id)
GROUP BY ds.state_id, a.crop_year, sl.land_area_ha;
