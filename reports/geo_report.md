# Geospatial report: districts and boundaries

Generated 2026-12-15 13:27 UTC by `uv run pula run`. Boundaries: geoBoundaries gbOpen IND ADM2 (boundary year 2021, source Pathways Data Pvt. Ltd., lgdirectory.gov.in, full geometry).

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
| split_after_data_period | 2 | 2 | KARBI ANGLONG, WARANGAL |
| moved_to_another_state | 2 | 2 | KARGIL, LEH LADAKH |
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

## Land area

Land area is computed in an Albers equal-area projection centred on India (standard parallels 12N and 28N, central meridian 80E), as m^2 / 10,000 = hectares, and stored in `mart.boundary_district.land_area_ha`. Areas in the files' own CRS (EPSG:4326) would be in square degrees, which shrink towards the poles and are not an area unit.

Checks on the computed areas:

- **Projection error:** on 40 random districts, the projected area differs from the exact geodesic area on the WGS84 ellipsoid by at most 0.0003%.
- **geoBoundaries' own statistics:** mean district area 4,453.8 km^2 here vs 4,449.7 km^2 in the geoBoundaries API metadata (+0.09%).
- **Published totals:** India 327.4 million ha vs 328.7 million ha official. 9 of the 11 states below are within 0.3%; the others are West Bengal (-1.5%), Goa (-1.6%), which fits coastline and tidal water (the Sundarbans in West Bengal) being drawn differently. The official figures are Census of India 2011 values recalled for this check (see AI_USAGE.md) and should be confirmed against the Census tables.

| boundary_state | official_area_km2 | computed_km2 | difference |
|---|---|---|---|
| India | 3,287,263 | 3,273,556 | -0.4% |
| Rajasthan | 342,239 | 342,171 | -0.0% |
| Madhya Pradesh | 308,252 | 308,253 | +0.0% |
| Maharashtra | 307,713 | 307,436 | -0.1% |
| Uttar Pradesh | 240,928 | 241,119 | +0.1% |
| Karnataka | 191,791 | 192,022 | +0.1% |
| Tamil Nadu | 130,060 | 129,914 | -0.1% |
| Bihar | 94,163 | 94,033 | -0.1% |
| West Bengal | 88,752 | 87,407 | -1.5% |
| Punjab | 50,362 | 50,511 | +0.3% |
| Kerala | 38,863 | 38,911 | +0.1% |
| Goa | 3,702 | 3,643 | -1.6% |


## Are the reported crop areas plausible?

For every matched district and year, the crop data's area was compared with the district's land area (aggregate crops and duplicate Whole Year rows left out; non-tonne crops included, since their area is still in hectares). Two measures:

- **Peak-season share** = (largest single season + Whole Year crops) / land area. Land in use at one time cannot exceed the land, so a share above 1 is a contradiction. Taking the largest season rather than adding overlapping labels (Kharif vs Autumn/Winter) makes this a lower bound.
- **Gross share** = all seasons / land area. Double cropping can push this above 1, but India's highest cropping intensity is about 1.9 (Punjab) on less than 90% net sown area, so above 2 cannot be explained by double cropping.

| district_years | peak_season_exceeds_land | gross_area_exceeds_limit_only | districts_affected | median_peak_share | median_gross_share |
|---|---|---|---|---|---|
| 9,839 | 402 | 0 | 75 | 0.440 | 0.640 |


The median district has 44% of its land under crops in its busiest season, which is in line with India's net sown area of a little over 40% of geographic area. Every failure breaches the peak-season rule; none fails on gross area alone.

**Why districts fail.** Classified from each district's pattern over time (`mart.district_area_issue`):

| likely_cause | districts | district_years | districts_most_years_first |
|---|---|---|---|
| territory_lost_after_data_period | 10 | 151 | NAGAPATTINAM, KARIMNAGAR, MAHBUBNAGAR, MEDAK, FIROZEPUR, WARANGAL, VADODARA, ... |
| split_during_data_period | 15 | 146 | SHAJAPUR, WEST TRIPURA, MORADABAD, ETAH, DURG, RAIPUR, FARIDABAD, SANGRUR, ... |
| isolated_years | 41 | 57 | PARBHANI, DHARMAPURI, BANGALORE RURAL, KARAIKAL, MEDINIPUR WEST, HOOGHLY, ... |
| recurring_unexplained | 9 | 48 | GHAZIABAD, JUNAGADH, MUZAFFARNAGAR, JEHANABAD, VELLORE, NAGAON, SIVASAGAR, ... |


- `split_during_data_period`: Fails until a new district appears in the same state's crop data, then passes: the early years describe the larger pre-split district. Its yield series has a territorial break at the split.
- `territory_lost_after_data_period`: Fails in at least half its years: the 2021 polygon is smaller than the district was in 1997-2015 (Telangana's 2016 reorganisation, Nagapattinam -> Mayiladuthurai in 2020).
- `isolated_years`: Fails in three years or fewer, often together with other districts of the same state in the same year: most likely an area error in the crop data for that state-year.
- `recurring_unexplained`: Fails in several but less than half of its years with no split visible in the crop data. Could be a boundary change not recorded here or repeated area errors; needs review with LGD history and the partner.


**1. Splits during the data period.** These districts stop failing within two years of new districts appearing in the same state's crop data (the column lists every new district in the state, not only those carved from this one). That fits the crop data being right and the comparison polygon being the post-split one:

| state_name | district_name | years_failing | new_districts_in_state_that_year | max_peak_share |
|---|---|---|---|---|
| Madhya Pradesh | SHAJAPUR | 1997-2012 | AGAR MALWA (2013) | 2 |
| Tripura | WEST TRIPURA | 1998-2011 | GOMATI (2012), KHOWAI (2012), SEPAHIJALA (2012), UNAKOTI (2012) | 1.150 |
| Uttar Pradesh | MORADABAD | 1997-2011 | HAPUR (2012), SAMBHAL (2012), SHAMLI (2012) | 1.270 |
| Uttar Pradesh | ETAH | 1997-2008 | AMETHI (2010), KASGANJ (2009) | 1.210 |
| Chhattisgarh | RAIPUR | 2000-2010 | BALOD (2011), BALODA BAZAR (2011), BALRAMPUR (2011), BEMETARA (2011), GARIYABAND (2011), KONDAGAON (2011), MUNGELI (2011), SUKMA (2011), SURAJPUR (2011) | 1.970 |
| Haryana | FARIDABAD | 1997-2007 | PALWAL (2008) | 2.030 |
| Chhattisgarh | DURG | 2000-2010 | BALOD (2011), BALODA BAZAR (2011), BALRAMPUR (2011), BEMETARA (2011), GARIYABAND (2011), KONDAGAON (2011), MUNGELI (2011), SUKMA (2011), SURAJPUR (2011) | 2.260 |
| Punjab | SANGRUR | 1997-2006 | BARNALA (2007), S.A.S NAGAR (2006), TARN TARAN (2006) | 1.280 |
| Tamil Nadu | PERAMBALUR | 1997-2007 | ARIYALUR (2008), TIRUPPUR (2008) | 1.320 |
| Punjab | AMRITSAR | 1997-2005 | BARNALA (2007), S.A.S NAGAR (2006), TARN TARAN (2006) | 1.420 |
| Haryana | GURGAON | 1997-2004 | MEWAT (2005) | 1.510 |
| Gujarat | PANCH MAHALS | 1997-2002 | ANAND (2003), DOHAD (2003), NARMADA (2003), NAVSARI (2003), PATAN (2003), PORBANDAR (2003) | 1.320 |
| Chhattisgarh | SURGUJA | 2000-2005 | BIJAPUR (2006), NARAYANPUR (2005) | 1.040 |
| Gujarat | KHEDA | 1997-2001 | ANAND (2003), DOHAD (2003), NARMADA (2003), NAVSARI (2003), PATAN (2003), PORBANDAR (2003) | 1.200 |
| Madhya Pradesh | JHABUA | 1999-2006 | ALIRAJPUR (2008), SINGRAULI (2008) | 1.260 |


**2. Territory lost after the data period.** These fail in most years. In Telangana the median district-year has a peak-season share of 1.00, against 0.31 for the state as a whole: the crop data is consistent at state level, but the 2021 polygons for Mahbubnagar, Karimnagar, Medak and the others cover only part of the 2014 districts.

| state_name | district_name | years_failing | max_peak_share |
|---|---|---|---|
| Punjab | FIROZEPUR | 16 of 18 | 3.040 |
| Telangana | MAHBUBNAGAR | 17 of 17 | 2.920 |
| Telangana | KARIMNAGAR | 17 of 17 | 2.580 |
| Tamil Nadu | NAGAPATTINAM | 17 of 17 | 2.030 |
| Telangana | WARANGAL | 16 of 17 | 1.750 |
| Telangana | MEDAK | 17 of 17 | 1.710 |
| Telangana | ADILABAD | 12 of 17 | 1.420 |
| Tamil Nadu | THIRUVARUR | 12 of 17 | 1.410 |
| Assam | NALBARI | 12 of 18 | 1.310 |
| Gujarat | VADODARA | 15 of 16 | 1.090 |


**3. Isolated and recurring failures.** Several districts of one state failing in the same year points to a state-level reporting problem rather than boundaries. State-years with three or more such districts:

| state_name | crop_year | districts_failing | districts |
|---|---|---|---|
| Madhya Pradesh | 2009 | 7 | DATIA, HARDA, INDORE, RAJGARH, TIKAMGARH, UJJAIN, VIDISHA |
| Odisha | 2012 | 6 | BARGARH, BHADRAK, CUTTACK, JAGATSINGHAPUR, KENDRAPARA, SONEPUR |
| Tamil Nadu | 1999 | 5 | CUDDALORE, DHARMAPURI, KANCHIPURAM, VELLORE, VILLUPURAM |
| Punjab | 1997 | 4 | BATHINDA, FARIDKOT, MANSA, MUKTSAR |
| Punjab | 1998 | 4 | KAPURTHALA, LUDHIANA, NAWANSHAHR, PATIALA |
| Tamil Nadu | 1998 | 4 | DHARMAPURI, KANCHIPURAM, VELLORE, VILLUPURAM |
| Uttar Pradesh | 1999 | 3 | GHAZIABAD, KANPUR NAGAR, MUZAFFARNAGAR |
| Uttar Pradesh | 2000 | 3 | GHAZIABAD, KANPUR NAGAR, MUZAFFARNAGAR |
| Uttar Pradesh | 2001 | 3 | GHAZIABAD, KANPUR NAGAR, MUZAFFARNAGAR |
| Uttar Pradesh | 2002 | 3 | GHAZIABAD, KANPUR NAGAR, MUZAFFARNAGAR |


Mahe (Puducherry) is the most extreme single case: up to 14,858 ha of crops in one season on 888 ha of land. Mahe is a town of about 9 km^2, so the polygon is right and the crop areas are wrong.


**State-level check.** Splits inside a state do not change the state's land, so the same test at state level isolates crop-data problems from boundary problems. 1 state(s) fail in any year; the highest shares:

| state_name | years | max_peak_share | max_gross_share | years_failing |
|---|---|---|---|---|
| Puducherry | 17 | 1.060 | 1.170 | 1 |
| Punjab | 18 | 0.860 | 1.450 | 0 |
| Haryana | 16 | 0.830 | 1.350 | 0 |
| Kerala | 18 | 0.680 | 0.720 | 0 |
| Madhya Pradesh | 17 | 0.670 | 0.760 | 0 |
| Uttar Pradesh | 18 | 0.610 | 1 | 0 |
| West Bengal | 18 | 0.600 | 0.960 | 0 |
| Odisha | 19 | 0.570 | 0.840 | 0 |


**What this means for the yield series.**

1. Yields are production / area from the crop data, so causes 1 and 2 do not change any yield value. The rows are flagged (`crop_area_within_land_area` in `dq_flags`) rather than excluded.
2. Cause 1 does matter for pricing: a district split during the period has a series whose early years cover more land than its later years. Its long-run average mixes two territories and should be rebuilt from the parent and child series, or start at the split.
3. Wherever area is used as a weight or exposure measure, shrunken 2021 polygons overstate cropping intensity. The fix is boundaries from the data period (Census 2011 districts) or an LGD parent-child crosswalk.
4. The isolated and recurring failures (state-years such as Madhya Pradesh 2009, Odisha 2012 and Tamil Nadu 1998-2000, and Mahe) should go back to the partner. If the areas are inflated, the yields in those rows are understated, which would look like a bad year to an index product.

## Rice yield 2010-2014 (Part C output)

`outputs/rice_yield_2010_2014.gpkg` has one feature per 2021 district polygon (layer `rice_yield_2010_2014`, EPSG:4326, full geometry) plus a `states` layer; `reports/rice_yield_map.png` maps it. For each crop district, each year's yield is total rice production / total rice area over that year's seasons (area-weighted), and the five annual yields are averaged. Only rows in the yield series are used, so no unit, zero, duplicate or implausible values reach the map.

| data_status | polygons | meaning |
|---|---|---|
| ok | 506 | Matched district with rice yields in at least 3 of the 5 years. |
| no_crop_district | 81 | No crop-data district for this polygon (created after 2015, or outside the data). |
| no_rice_in_series | 77 | Matched district, but no 2010-2014 rice row passed the data quality rules. |
| low_coverage | 67 | Rice yields in fewer than 3 of the 5 years; shown hatched on the map. |
| parent_value_on_successor | 4 | District split after 2015; each successor polygon shows the parent's value. |


575 crop districts have a value. Median 2.15 t/ha, range 0.12 to 5.15 t/ha. 100 districts include at least one year flagged as a statistical outlier in its own series; those years are kept (they may be real bad years) and counted in `years_with_outlier_flag`.


67 districts have fewer than 3 years of rice yield in the window. They are concentrated in states with thin reporting in 2010-2014 (Rajasthan (21), Jammu and Kashmir (19), Himachal Pradesh (11), Meghalaya (4), Maharashtra (4), Andaman and Nicobar Islands (3)); Rajasthan and Himachal Pradesh, for example, stop reporting after 2010. Their averages rest on one or two years and should not be used for pricing without more data.


Highest and lowest averages among districts with at least 3 years:

| crop_state | crop_district | rice_yield_t_ha | n_years | min_annual_yield_t_ha | max_annual_yield_t_ha | mean_rice_area_ha |
|---|---|---|---|---|---|---|
| Tamil Nadu | DINDIGUL | 5.019 | 4 | 3.251 | 6.084 | 12,804 |
| Tamil Nadu | KANNIYAKUMARI | 4.929 | 4 | 4.663 | 5.423 | 14,909 |
| Tamil Nadu | TIRUNELVELI | 4.890 | 4 | 4.023 | 5.828 | 68,543 |
| Tamil Nadu | THENI | 4.718 | 4 | 4.065 | 5.370 | 13,228 |
| Punjab | SANGRUR | 4.570 | 5 | 4.336 | 4.727 | 273,200 |



| crop_state | crop_district | rice_yield_t_ha | n_years | min_annual_yield_t_ha | max_annual_yield_t_ha | mean_rice_area_ha |
|---|---|---|---|---|---|---|
| Maharashtra | SOLAPUR | 0.264 | 5 | 0.250 | 0.286 | 520 |
| Maharashtra | OSMANABAD | 0.322 | 5 | 0.191 | 0.489 | 11,920 |
| Maharashtra | PARBHANI | 0.326 | 4 | 0.071 | 0.450 | 1,950 |
| Maharashtra | NANDED | 0.409 | 5 | 0.125 | 0.525 | 2,960 |
| Maharashtra | HINGOLI | 0.434 | 3 | 0.333 | 0.636 | 766.667 |


The lowest averages are all in Maharashtra, where rice is a minor crop in these districts. Averages below 0.5 t/ha are well under any irrigated or rainfed norm and should be confirmed with the partner before pricing. State medians (states with at least 3 such districts):

| crop_state | districts | median_t_ha |
|---|---|---|
| Tamil Nadu | 31 | 4.120 |
| Punjab | 22 | 3.870 |
| Andhra Pradesh | 13 | 3.310 |
| Puducherry | 3 | 3.050 |
| Telangana | 9 | 3 |
| Tripura | 8 | 2.840 |
| Haryana | 20 | 2.820 |
| West Bengal | 18 | 2.720 |
| Karnataka | 30 | 2.720 |
| Kerala | 14 | 2.560 |
| Uttar Pradesh | 75 | 2.300 |
| Gujarat | 16 | 2.220 |
| Nagaland | 11 | 2.110 |
| Assam | 27 | 2.070 |
| Bihar | 38 | 2.020 |
| Meghalaya | 7 | 1.870 |
| Sikkim | 4 | 1.810 |
| Chhattisgarh | 27 | 1.660 |
| Odisha | 30 | 1.500 |
| Uttarakhand | 13 | 1.410 |
| Maharashtra | 25 | 1.280 |
| Madhya Pradesh | 48 | 1.250 |
| Arunachal Pradesh | 16 | 1.240 |


The ordering is plausible: Tamil Nadu, Punjab and Andhra Pradesh, where rice is largely irrigated, come first, and the rainfed central and western states come last. This is a sense check, not a validation against official state yields.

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
- **A polygon named "DATA NOT AVAILABLE"** (1) in Ladakh, 8.6 million ha. It matches no crop district, so it has no yield; it stays in the GeoPackage with `data_status` `no_crop_district` and is counted in the India land total, as the official total also includes areas under dispute.
- **Older names in places.** geoBoundaries uses Jyotiba Phule Nagar, Mahamaya Nagar and Kanshiram Nagar for Amroha, Hathras and Kasganj, names those districts dropped in 2012.
