-- One row per season label. Unknown seasons never reach the mart: the
-- year_and_season_valid check blocks the load first.
CREATE TABLE mart.dim_season (
    season_id      INTEGER PRIMARY KEY,   -- = season_order, so ORDER BY season_id is calendar order
    season_key     VARCHAR NOT NULL UNIQUE,
    season         VARCHAR NOT NULL UNIQUE,
    is_whole_year  BOOLEAN NOT NULL
);

INSERT INTO mart.dim_season
SELECT season_order, season_key, season, is_whole_year
FROM ref.season;
