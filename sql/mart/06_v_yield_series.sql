-- Readable view for the pricing team: the yield series with names instead of ids.
-- Only rows that passed every rule (in_yield_series) are included.
CREATE VIEW mart.v_yield_series AS
SELECT
    st.state_name,
    d.district_name,
    f.crop_year,
    s.season,
    k.crop_name,
    f.area_ha,
    f.production      AS production_t,
    f.yield_t_per_ha,
    f.dq_flags,
    f.district_id,
    f.season_id,
    f.crop_id,
    f._row_id
FROM mart.fact_crop_production AS f
JOIN mart.dim_district AS d  USING (district_id)
JOIN mart.dim_state    AS st USING (state_id)
JOIN mart.dim_season   AS s  USING (season_id)
JOIN mart.dim_crop     AS k  USING (crop_id)
WHERE f.in_yield_series;
