-- Raw layer (bronze): the partner CSV exactly as delivered.
-- Every column is VARCHAR so nothing is coerced or lost on the way in.
-- Empty fields load as NULL; no other change is made to cell values.
-- Lineage columns are prefixed with an underscore.
--
-- Parameters (bound by src/pula/ingest.py):
--   $source_file  file name of the delivery
--   $sha256       checksum of the delivery
-- Expects a temp table _stage_crop_production created from read_csv.

CREATE OR REPLACE TABLE raw.crop_production AS
SELECT
    -- 1-based data row number in the source file. Temp-table rowids are in insertion
    -- (file) order but do not start at 0, so number them rather than use them directly.
    CAST(row_number() OVER (ORDER BY s.rowid) AS BIGINT) AS _row_id,
    s.State_Name,
    s.District_Name,
    s.Crop_Year,
    s.Season,
    s.Crop,
    s.Area,
    s.Production,
    $source_file                AS _source_file,
    $sha256                     AS _source_sha256,
    current_timestamp           AS _loaded_at
FROM _stage_crop_production AS s
ORDER BY _row_id;
