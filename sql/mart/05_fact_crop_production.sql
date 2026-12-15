-- Fact: one row per district, crop year, season and crop.
-- The primary key is enforced, so a duplicate natural key fails the build even
-- if the natural_key_unique DQ check were skipped.
--
-- Every clean row is kept. Whether a row may be used for pricing is recorded,
-- not decided by deleting it:
--   yield_t_per_ha   production / area, only where both are positive and production is in tonnes
--   yield_status     'ok', or the first reason the row is not in the yield series
--   in_yield_series  yield_status = 'ok'
--   dq_flags         every DQ check the row failed (warn and block, flag and exclude)
CREATE TABLE mart.fact_crop_production (
    district_id      INTEGER NOT NULL REFERENCES mart.dim_district (district_id),
    crop_year        INTEGER NOT NULL,
    season_id        INTEGER NOT NULL REFERENCES mart.dim_season (season_id),
    crop_id          INTEGER NOT NULL REFERENCES mart.dim_crop (crop_id),
    _row_id          BIGINT  NOT NULL UNIQUE,   -- lineage to clean and raw
    area_ha          DOUBLE,
    production       DOUBLE,
    production_unit  VARCHAR NOT NULL,
    yield_t_per_ha   DOUBLE,
    yield_status     VARCHAR NOT NULL,
    in_yield_series  BOOLEAN NOT NULL,
    dq_flags         VARCHAR[] NOT NULL,
    PRIMARY KEY (district_id, crop_year, season_id, crop_id)
);

COMMENT ON TABLE mart.fact_crop_production IS
    'One row per district, crop year, season and crop. Use rows with in_yield_series = true for yield analysis.';
COMMENT ON COLUMN mart.fact_crop_production.area_ha IS 'Cropped area in hectares (ha).';
COMMENT ON COLUMN mart.fact_crop_production.production IS 'Production in production_unit (tonnes for most crops; bales or nuts for some).';
COMMENT ON COLUMN mart.fact_crop_production.yield_t_per_ha IS 'Yield in tonnes per hectare (t/ha) = production / area_ha. NULL unless production is in tonnes and both values are positive.';
COMMENT ON COLUMN mart.fact_crop_production.yield_status IS 'ok, or why the row is not in the yield series: missing_production, missing_area, aggregate_crop, non_tonne_unit, zero_area, zero_or_negative_production, or a DQ check id with action exclude.';

INSERT INTO mart.fact_crop_production
WITH flags AS (
    SELECT
        _row_id,
        list(check_id ORDER BY check_id)              AS dq_flags,
        min(check_id) FILTER (WHERE action = 'exclude') AS exclude_check
    FROM dq.row_flags
    GROUP BY _row_id
)
SELECT
    d.district_id,
    c.crop_year,
    s.season_id,
    k.crop_id,
    c._row_id,
    c.area_ha,
    c.production,
    k.production_unit,
    CASE
        WHEN k.production_unit = 'tonnes' AND c.area_ha > 0 AND c.production > 0
        THEN c.production / c.area_ha
    END AS yield_t_per_ha,
    CASE
        WHEN c.production IS NULL          THEN 'missing_production'
        WHEN c.area_ha IS NULL             THEN 'missing_area'
        WHEN k.is_aggregate                THEN 'aggregate_crop'
        WHEN k.production_unit <> 'tonnes' THEN 'non_tonne_unit'
        WHEN c.area_ha <= 0                THEN 'zero_area'
        WHEN c.production <= 0             THEN 'zero_or_negative_production'
        WHEN f.exclude_check IS NOT NULL   THEN f.exclude_check
        ELSE 'ok'
    END AS yield_status,
    yield_status = 'ok',
    coalesce(f.dq_flags, []::VARCHAR[])
FROM clean.crop_production AS c
JOIN mart.dim_state    AS st ON st.state_key = c.state_key
JOIN mart.dim_district AS d  ON d.state_id = st.state_id AND d.district_key = c.district_key
JOIN mart.dim_season   AS s  ON s.season_key = c.season_key
JOIN mart.dim_crop     AS k  ON k.crop_key = c.crop_key
LEFT JOIN flags        AS f  ON f._row_id = c._row_id
ORDER BY c._row_id;
