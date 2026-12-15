-- One row per crop, carrying the unit and plausibility decisions from ref.crop.
-- A crop that appears in the data but not in the seed is still added, with unit
-- 'unknown', so its rows are kept but stay out of the yield series. The DQ
-- report lists such crops.
CREATE TABLE mart.dim_crop (
    crop_id                 INTEGER PRIMARY KEY,
    crop_key                VARCHAR NOT NULL UNIQUE,
    crop_name               VARCHAR NOT NULL,
    production_unit         VARCHAR NOT NULL,
    is_aggregate            BOOLEAN NOT NULL,
    in_yield_series         BOOLEAN NOT NULL,   -- unit is tonnes and the crop is not a total of other rows
    max_plausible_t_per_ha  DOUBLE,
    in_seed                 BOOLEAN NOT NULL
);

INSERT INTO mart.dim_crop
WITH crops AS (
    SELECT crop_key, crop_name, production_unit, is_aggregate, max_plausible_t_per_ha, true AS in_seed
    FROM ref.crop
    UNION ALL
    SELECT crop_key, min(crop_name), 'unknown', false, NULL, false
    FROM clean.crop_production
    WHERE crop_key NOT IN (SELECT crop_key FROM ref.crop)
    GROUP BY crop_key
)
SELECT
    row_number() OVER (ORDER BY crop_key),
    crop_key,
    crop_name,
    production_unit,
    is_aggregate,
    production_unit = 'tonnes' AND NOT is_aggregate,
    max_plausible_t_per_ha,
    in_seed
FROM crops;
