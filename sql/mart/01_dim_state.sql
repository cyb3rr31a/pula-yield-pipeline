-- One row per state or union territory in the crop data.
-- state_id is numbered from the sorted natural key, so the same input always
-- gives the same ids (see DESIGN.md for keeping ids stable across deliveries).
CREATE TABLE mart.dim_state (
    state_id    INTEGER PRIMARY KEY,
    state_key   VARCHAR NOT NULL UNIQUE,   -- pula_norm(state name)
    state_name  VARCHAR NOT NULL
);

INSERT INTO mart.dim_state
SELECT row_number() OVER (ORDER BY state_key), state_key, min(state_name)
FROM clean.crop_production
GROUP BY state_key;
