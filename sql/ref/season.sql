-- Reference: season labels. Source: sql/seeds/season.csv.
CREATE OR REPLACE TABLE ref.season (
    season_key     VARCHAR PRIMARY KEY,  -- pula_norm(raw label), what raw rows join on
    season         VARCHAR NOT NULL UNIQUE,
    season_order   INTEGER NOT NULL,
    is_whole_year  BOOLEAN NOT NULL
);

INSERT INTO ref.season
SELECT pula_norm(season_raw), season, season_order, is_whole_year
FROM read_csv({seed}, header = true, columns = {
    'season_raw': 'VARCHAR', 'season': 'VARCHAR', 'season_order': 'INTEGER', 'is_whole_year': 'BOOLEAN'
});
