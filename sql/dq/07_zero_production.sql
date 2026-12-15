-- id: zero_production
-- dimension: plausibility
-- severity: warn
-- action: flag
-- rule: Production is not exactly zero when area is positive.
-- rationale: The profile shows these zeros are mostly unreported values, not crop failure: 19 crops are zero in every row they appear, and zeros cluster in a few state-years (Madhya Pradesh, Tamil Nadu and Rajasthan in 2002-03). A zero yield would read as total loss and trigger payouts, so the yield is left NULL. The rows are flagged rather than deleted because some may be real failures (2002 was a drought year) and need partner confirmation.
SELECT _row_id, state_name, district_name, crop_year, season, crop_name, area_ha, production
FROM clean.crop_production
WHERE area_ha > 0 AND production = 0
