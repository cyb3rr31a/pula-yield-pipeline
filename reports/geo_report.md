# Geospatial report: districts and boundaries

Generated 2026-12-15 11:10 UTC by `uv run pula run`. Boundaries: geoBoundaries gbOpen IND ADM2 (boundary year 2021, source Pathways Data Pvt. Ltd., lgdirectory.gov.in, full geometry).

## Match rate

Each district in the crop data (a state + district name pair) is matched to one or more geoBoundaries ADM2 polygons. Automatic matching uses exact names, names with spaces removed, and fuzzy matching; the alias seed `sql/seeds/district_alias.csv` holds reviewed fixes for the rest, each with a reason.

| | districts | fact rows | crop area in the yield series |
|---|---|---|---|
| Automatic matching only | 606 of 652 (92.9%) | 93.0% | 94.1% |
| With the reviewed alias seed | 652 of 652 (100.0%) | 100.0% | 100.0% |

## How districts were matched

| match_method | districts | polygons | min_score |
|---|---|---|---|
| exact | 561 | 561 | 100 |
| normalised | 6 | 6 | 100 |
| fuzzy | 39 | 39 | 85.700 |
| alias | 44 | 44 | 100 |
| alias_split | 2 | 4 | 100 |


`normalised` = same name once spaces and the word DISTRICT are removed (Kushi Nagar = Kushinagar). `alias_split` = a district split after 2015 with no successor keeping its name, mapped to all its successor polygons.

## Districts the automatic matcher could not place

All of them are listed in `reports/unmatched_districts.csv` with the reason, the closest polygon name, how they were resolved and how to resolve that type of failure. 0 remain unmatched after review.

| reason | districts | resolved | examples |
|---|---|---|---|
| renamed_or_spelling | 41 | 41 | 24 PARAGANAS NORTH, 24 PARAGANAS SOUTH, AGAR MALWA, AMROHA, BEED, BENGALURU URBAN, ... |
| moved_to_another_state | 2 | 2 | KARGIL, LEH LADAKH |
| split_after_data_period | 2 | 2 | KARBI ANGLONG, WARANGAL |
| boundary_state_assignment_error | 1 | 1 | YANAM |

## A name match is not a territory match

The boundaries are a 2021 snapshot; the crop data covers 1997-2015. Many districts were split in between, and in most splits the parent kept its name. Adilabad in Telangana, for example, matches the 2021 Adilabad polygon exactly, but in 2014 it also covered what are now Mancherial, Nirmal and Komaram Bheem. The name match is right; the polygon is smaller than the district the data describes.

81 polygons have no crop data. Some belong to areas the crop data never covers (Delhi, Lakshadweep, Daman, Diu); most are districts created after 2015, whose land was reported under a parent district. States with such polygons:

| state | crop_districts_matched_here | polygons_2021 | polygons_without_crop_data |
|---|---|---|---|
| Telangana | 10 | 33 | 22 |
| Delhi | 0 | 11 | 11 |
| Arunachal Pradesh | 18 | 25 | 7 |
| Gujarat | 26 | 33 | 7 |
| Manipur | 9 | 16 | 7 |
| Tamil Nadu | 31 | 38 | 7 |
| Assam | 27 | 33 | 5 |
| West Bengal | 18 | 23 | 5 |
| Mizoram | 8 | 11 | 3 |
| Dadra and Nagar Haveli and Daman and Diu | 1 | 3 | 2 |
| Chhattisgarh | 27 | 28 | 1 |
| Ladakh | 2 | 3 | 1 |
| Lakshadweep | 0 | 1 | 1 |
| Madhya Pradesh | 51 | 52 | 1 |
| Maharashtra | 35 | 36 | 1 |


Effect: the yield of a matched district is still correct (it is a ratio), but on the map the new districts appear as having no data, and any comparison of crop area with polygon land area overstates the cropped share for parents that lost territory. The land-area check below shows how large this is. The fix is historical boundaries for the data period (for example Census 2011 districts) or an LGD parent-child crosswalk to dissolve successor polygons back into their 2015 parents.

## Fuzzy matches (for review)

Fuzzy matching (rapidfuzz `token_sort_ratio` of 85 or more, within the same state, only against polygons no exact match had claimed) placed 39 districts. All were checked by eye; the lowest scores are transliteration variants, not different districts.

| state_name | crop_name | polygon_name | match_score |
|---|---|---|---|
| Jammu and Kashmir | RAJAURI | Rajouri | 85.700 |
| Jharkhand | KODERMA | Kodarma | 85.700 |
| Tripura | UNAKOTI | Unokoti | 85.700 |
| Rajasthan | CHITTORGARH | Chittaurgarh | 87 |
| Tamil Nadu | KANCHIPURAM | Kancheepuram | 87 |
| Assam | MARIGAON | Morigaon | 87.500 |
| Jammu and Kashmir | BANDIPORA | Bandipore | 88.900 |
| Jharkhand | SAHEBGANJ | Sahibganj | 88.900 |
| Karnataka | CHIKBALLAPUR | Chikkaballapura | 88.900 |
| Uttar Pradesh | SHRAVASTI | Shrawasti | 88.900 |
| Maharashtra | AHMEDNAGAR | Ahmadnagar | 90 |
| Tamil Nadu | VILLUPURAM | Viluppuram | 90 |
| Telangana | RANGAREDDI | Rangareddy | 90 |
| Rajasthan | JALORE | Jalor | 90.900 |
| Uttar Pradesh | SANT KABEER NAGAR | Sant Kabir Nagar | 90.900 |
| Uttar Pradesh | SHAMLI | Samli | 90.900 |
| Karnataka | UTTAR KANNAD | Uttara Kannada | 92.300 |
| Maharashtra | GONDIA | Gondiya | 92.300 |
| Bihar | PURBI CHAMPARAN | Purba Champaran | 93.300 |
| Chhattisgarh | BEMETARA | Bemetra | 93.300 |
| Karnataka | DAKSHIN KANNAD | Dakshina Kannada | 93.300 |
| Maharashtra | BULDHANA | Buldana | 93.300 |
| Uttarakhand | HARIDWAR | Hardwar | 93.300 |
| West Bengal | PURULIA | Puruliya | 93.300 |
| Jammu and Kashmir | BARAMULLA | Baramula | 94.100 |
| Punjab | FIROZEPUR | Firozpur | 94.100 |
| Telangana | HYDERABAD | Hydrabad | 94.100 |
| Chhattisgarh | GARIYABAND | Gariaband | 94.700 |
| Karnataka | DAVANGERE | Davanagere | 94.700 |
| Rajasthan | JHUNJHUNU | Jhunjhunun | 94.700 |
| West Bengal | BARDHAMAN | Barddhaman | 94.700 |
| Uttar Pradesh | MAHARAJGANJ | Mahrajganj | 95.200 |
| Odisha | NABARANGPUR | Nabarangapur | 95.700 |
| Telangana | MAHBUBNAGAR | Mahabubnagar | 95.700 |
| Andaman and Nicobar Islands | SOUTH ANDAMANS | South Andaman | 96.300 |
| Andhra Pradesh | VISAKHAPATANAM | Visakhapatnam | 96.300 |
| Uttarakhand | UDAM SINGH NAGAR | Udham Singh Nagar | 97 |
| West Bengal | DINAJPUR UTTAR | Uttar Dinajpur | 100 |
| West Bengal | DINAJPUR DAKSHIN | Dakshin Dinajpur | 100 |

## Problems found in the boundary files

- **No parent state on ADM2.** The district file has no state column, so each polygon was assigned to the state containing its representative point. Seven district names occur in two states (Aurangabad, Balrampur, Bijapur, Bilaspur, Hamirpur, Pratapgarh, Raigarh); matching within the state keeps them apart.
- **Yanam is assigned to Andhra Pradesh.** Yanam is an enclave of Puducherry, but the ADM1 Andhra Pradesh polygon covers it. Fixed with a cross-state alias, and flagged as a file problem.
- **A polygon named "DATA NOT AVAILABLE"** (1) in Ladakh. It matches no crop district and is left out of the map's data layer.
- **Older names in places.** geoBoundaries uses Jyotiba Phule Nagar, Mahamaya Nagar and Kanshiram Nagar for Amroha, Hathras and Kasganj, names those districts dropped in 2012.
