-- One row per district within a state. District names alone are not unique:
-- six names (e.g. AURANGABAD, BILASPUR) exist in two states, so the natural key
-- is (state, district).
CREATE TABLE mart.dim_district (
    district_id    INTEGER PRIMARY KEY,
    state_id       INTEGER NOT NULL REFERENCES mart.dim_state (state_id),
    district_key   VARCHAR NOT NULL,       -- pula_norm(district name)
    district_name  VARCHAR NOT NULL,
    first_year     INTEGER NOT NULL,       -- first and last crop year reported
    last_year      INTEGER NOT NULL,
    UNIQUE (state_id, district_key)
);

INSERT INTO mart.dim_district
SELECT
    row_number() OVER (ORDER BY s.state_key, c.district_key),
    s.state_id,
    c.district_key,
    min(c.district_name),
    min(c.crop_year),
    max(c.crop_year)
FROM clean.crop_production AS c
JOIN mart.dim_state AS s USING (state_key)
GROUP BY s.state_id, s.state_key, c.district_key;
