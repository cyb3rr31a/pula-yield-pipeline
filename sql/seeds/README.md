# Seeds

Reference data that encodes reviewed decisions. The pipeline loads these into the `ref` schema on every run; edit them here, never in the database.

| File | Table | What it decides |
|---|---|---|
| `season.csv` | `ref.season` | Maps raw season labels (matched after name normalisation) to a standard label and sort order. Unknown seasons fail a DQ check. |
| `crop.csv` | `ref.crop` | Production unit per crop, whether the crop is an aggregate of other rows, and a generous agronomic upper bound on yield (t/ha) where one is known. |

Evidence for the crop decisions is in `reports/profile.md` (sections 6, 11 and 13).

Rules:
- A crop is in the yield series only if `production_unit = 'tonnes'` and `is_aggregate = false`.
- Non-tonne units are labelled, not converted: the profile shows states used different units for the same crop.
- `max_plausible_t_per_ha` is blank where no reliable bound is known; those crops fall back to a statistical outlier rule.
- Crop names are joined on the normalised key, so spacing and case differences in the source do not matter.
