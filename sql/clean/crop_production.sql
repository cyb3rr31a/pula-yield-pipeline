-- Clean layer (silver): one row per raw row, typed and tidied.
-- Nothing is dropped here. Rows that fail parsing keep NULLs plus a flag, so the
-- DQ checks can count and report them against the raw row (_row_id).
--
-- Display columns (*_name) keep the source wording, trimmed and with whitespace
-- collapsed. Key columns (*_key) are pula_norm() output and are what joins use.

CREATE OR REPLACE TABLE clean.crop_production (
    _row_id               BIGINT  PRIMARY KEY,   -- lineage back to raw.crop_production
    state_name            VARCHAR,
    state_key             VARCHAR,
    district_name         VARCHAR,
    district_key          VARCHAR,
    crop_year             INTEGER,
    season                VARCHAR,               -- standard label from ref.season, else tidied raw text
    season_key            VARCHAR,
    crop_name             VARCHAR,               -- standard name from ref.crop, else tidied raw text
    crop_key              VARCHAR,
    area_ha               DOUBLE,                -- hectares (data.gov.in)
    production            DOUBLE,                -- unit depends on crop, see ref.crop.production_unit
    season_known          BOOLEAN NOT NULL,      -- season found in ref.season
    crop_known            BOOLEAN NOT NULL,      -- crop found in ref.crop
    crop_year_unparsed    BOOLEAN NOT NULL,      -- raw value present but not an integer
    area_unparsed         BOOLEAN NOT NULL,      -- raw value present but not a number
    production_unparsed   BOOLEAN NOT NULL
);

INSERT INTO clean.crop_production
WITH typed AS (
    SELECT
        r._row_id,
        pula_tidy(r.State_Name)                       AS state_name,
        pula_norm(r.State_Name)                       AS state_key,
        pula_tidy(r.District_Name)                    AS district_name,
        pula_norm(r.District_Name)                    AS district_key,
        pula_to_year(r.Crop_Year)                     AS crop_year,
        pula_tidy(r.Season)                           AS season_text,
        pula_norm(r.Season)                           AS season_key,
        pula_tidy(r.Crop)                             AS crop_text,
        pula_norm(r.Crop)                             AS crop_key,
        pula_to_number(r.Area)                        AS area_ha,
        pula_to_number(r.Production)                  AS production,
        pula_tidy(r.Crop_Year)  IS NOT NULL           AS has_year,
        pula_tidy(r.Area)       IS NOT NULL           AS has_area,
        pula_tidy(r.Production) IS NOT NULL           AS has_production
    FROM raw.crop_production AS r
)
SELECT
    t._row_id,
    t.state_name,
    t.state_key,
    t.district_name,
    t.district_key,
    t.crop_year,
    coalesce(s.season, t.season_text),
    t.season_key,
    coalesce(c.crop_name, t.crop_text),
    t.crop_key,
    t.area_ha,
    t.production,
    s.season_key IS NOT NULL,
    c.crop_key IS NOT NULL,
    t.has_year AND t.crop_year IS NULL,
    t.has_area AND t.area_ha IS NULL,
    t.has_production AND t.production IS NULL
FROM typed AS t
LEFT JOIN ref.season AS s ON s.season_key = t.season_key
LEFT JOIN ref.crop   AS c ON c.crop_key   = t.crop_key
ORDER BY t._row_id;
