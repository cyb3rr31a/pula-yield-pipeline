-- Reference: crop units and plausibility bounds. Source: sql/seeds/crop.csv.
-- The primary key on crop_key rejects a seed that lists the same crop twice
-- under spellings that normalise to the same key.
CREATE OR REPLACE TABLE ref.crop (
    crop_key                VARCHAR PRIMARY KEY,
    crop_name               VARCHAR NOT NULL,
    production_unit         VARCHAR NOT NULL
        CHECK (production_unit IN ('tonnes', 'bales_170kg', 'bales_180kg', 'mixed_tonnes_or_nuts', 'unknown')),
    is_aggregate            BOOLEAN NOT NULL,
    max_plausible_t_per_ha  DOUBLE CHECK (max_plausible_t_per_ha > 0),
    note                    VARCHAR
);

INSERT INTO ref.crop
SELECT pula_norm(crop_name), pula_tidy(crop_name), production_unit, is_aggregate, max_plausible_t_per_ha, note
FROM read_csv({seed}, header = true, columns = {
    'crop_name': 'VARCHAR', 'production_unit': 'VARCHAR', 'is_aggregate': 'BOOLEAN',
    'max_plausible_t_per_ha': 'DOUBLE', 'note': 'VARCHAR'
});
