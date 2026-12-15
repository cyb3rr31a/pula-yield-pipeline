# Seeds

Reference data that encodes reviewed decisions. The pipeline loads these into the `ref` schema on every run; edit them here, never in the database.

| File | Table | What it decides |
|---|---|---|
| `season.csv` | `ref.season` | Maps raw season labels (matched after name normalisation) to a standard label and sort order. Unknown seasons fail a DQ check. |
| `crop.csv` | `ref.crop` | Production unit per crop, whether the crop is an aggregate of other rows, and a generous agronomic upper bound on yield (t/ha) where one is known. |
| `state_alias.csv` | (read by `geo.py`) | Crop-data state name -> geoBoundaries ADM1 name where they differ. |
| `district_alias.csv` | (read by `geo.py`) | Reviewed district matches the automatic matcher cannot make. Each row has a `reason`: `renamed_or_spelling`, `split_after_data_period`, `moved_to_another_state` or `boundary_state_assignment_error`. `boundary_state` is filled only when the polygon is in a different state. Several rows for one district = a split mapped to all successor polygons. |

District alias rules:
- Only add an alias after checking it against an official source (LGD, lgdirectory.gov.in). Fuzzy matches are never promoted to aliases automatically.
- Map a split district to all its successor polygons only when no successor kept the parent's name (Warangal, Karbi Anglong). When the parent kept its name (Adilabad, Paschim Medinipur), the name match stands and the lost territory is reported in `reports/geo_report.md`.

Evidence for the crop decisions is in `reports/profile.md` (sections 6, 11 and 13).

Rules:
- A crop is in the yield series only if `production_unit = 'tonnes'` and `is_aggregate = false`.
- Non-tonne units are labelled, not converted: the profile shows states used different units for the same crop.
- `max_plausible_t_per_ha` is blank where no reliable bound is known; those crops fall back to a statistical outlier rule.
- Crop names are joined on the normalised key, so spacing and case differences in the source do not matter.
