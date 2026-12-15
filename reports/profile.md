# Raw data profile: crop_production.csv

Generated 2026-12-15 09:19 UTC from `raw.crop_production` (`crop_production.csv`, sha256 `5b2637058ca4…`, 246,091 rows).
Text is trimmed and numbers are parsed with TRY_CAST for profiling only; no cleaning rules are applied.

## 1. Nulls and unparseable values per column

| column | nulls | blank_after_trim | unparseable_numbers |
|---|---|---|---|
| State_Name | 0 | 0 |  |
| District_Name | 0 | 0 |  |
| Crop_Year | 0 | 0 | 0 |
| Season | 0 | 0 |  |
| Crop | 0 | 0 |  |
| Area | 0 | 0 | 0 |
| Production | 3,730 | 0 | 0 |

Distinct raw values of Area/Production that do not parse as numbers:

_(none)_

## 2. Crop years

| year | rows | states | districts |
|---|---|---|---|
| 1997 | 8,899 | 23 | 474 |
| 1998 | 11,533 | 27 | 497 |
| 1999 | 12,515 | 28 | 517 |
| 2000 | 13,658 | 31 | 546 |
| 2001 | 13,361 | 31 | 546 |
| 2002 | 16,671 | 32 | 568 |
| 2003 | 17,287 | 32 | 583 |
| 2004 | 14,117 | 33 | 588 |
| 2005 | 13,799 | 33 | 593 |
| 2006 | 14,328 | 32 | 583 |
| 2007 | 14,526 | 32 | 606 |
| 2008 | 14,550 | 30 | 584 |
| 2009 | 14,116 | 28 | 552 |
| 2010 | 14,065 | 30 | 585 |
| 2011 | 14,071 | 25 | 524 |
| 2012 | 13,410 | 24 | 520 |
| 2013 | 13,650 | 24 | 509 |
| 2014 | 10,973 | 22 | 430 |
| 2015 | 562 | 2 | 34 |

## 3. Season values

| raw_value | raw_length | trimmed | rows |
|---|---|---|---|
| `Kharif     ` | 11 | Kharif | 95,951 |
| `Rabi       ` | 11 | Rabi | 66,987 |
| `Whole Year ` | 11 | Whole Year | 57,305 |
| `Summer     ` | 11 | Summer | 14,841 |
| `Winter     ` | 11 | Winter | 6,058 |
| `Autumn     ` | 11 | Autumn | 4,949 |

## 4. States and districts

| states | state_district_pairs | distinct_district_names |
|---|---|---|
| 33 | 652 | 646 |


### States

| raw_value | districts | rows | first_year | last_year |
|---|---|---|---|---|
| `Andaman and Nicobar Islands` | 3 | 203 | 2000 | 2010 |
| `Andhra Pradesh` | 13 | 9,628 | 1997 | 2014 |
| `Arunachal Pradesh` | 18 | 2,546 | 1997 | 2014 |
| `Assam` | 27 | 14,628 | 1997 | 2014 |
| `Bihar` | 38 | 18,885 | 1997 | 2014 |
| `Chandigarh` | 1 | 90 | 1998 | 2010 |
| `Chhattisgarh` | 27 | 10,709 | 2000 | 2014 |
| `Dadra and Nagar Haveli` | 1 | 263 | 1998 | 2014 |
| `Goa` | 2 | 208 | 1997 | 2014 |
| `Gujarat` | 26 | 8,436 | 1997 | 2012 |
| `Haryana` | 21 | 5,875 | 1997 | 2012 |
| `Himachal Pradesh` | 12 | 2,494 | 1998 | 2010 |
| `Jammu and Kashmir ` | 22 | 1,634 | 1997 | 2014 |
| `Jharkhand` | 24 | 1,266 | 2002 | 2010 |
| `Karnataka` | 30 | 21,122 | 1997 | 2014 |
| `Kerala` | 14 | 4,261 | 1997 | 2014 |
| `Madhya Pradesh` | 51 | 22,943 | 1997 | 2013 |
| `Maharashtra` | 35 | 12,628 | 1997 | 2014 |
| `Manipur` | 9 | 1,267 | 1997 | 2007 |
| `Meghalaya` | 11 | 2,867 | 1997 | 2014 |
| `Mizoram` | 8 | 957 | 1997 | 2009 |
| `Nagaland` | 11 | 3,906 | 1997 | 2014 |
| `Odisha` | 30 | 13,575 | 1997 | 2015 |
| `Puducherry` | 4 | 876 | 1998 | 2014 |
| `Punjab` | 22 | 3,173 | 1997 | 2014 |
| `Rajasthan` | 33 | 12,514 | 1997 | 2010 |
| `Sikkim` | 4 | 714 | 1998 | 2015 |
| `Tamil Nadu` | 31 | 13,547 | 1997 | 2013 |
| `Telangana ` | 10 | 5,649 | 1997 | 2014 |
| `Tripura` | 8 | 1,412 | 1998 | 2014 |
| `Uttar Pradesh` | 75 | 33,306 | 1997 | 2014 |
| `Uttarakhand` | 13 | 4,896 | 2000 | 2014 |
| `West Bengal` | 18 | 9,613 | 1997 | 2014 |


### District names that appear under more than one state

| district | states | n_states |
|---|---|---|
| AURANGABAD | Bihar; Maharashtra | 2 |
| BALRAMPUR | Chhattisgarh; Uttar Pradesh | 2 |
| BIJAPUR | Chhattisgarh; Karnataka | 2 |
| BILASPUR | Chhattisgarh; Himachal Pradesh | 2 |
| HAMIRPUR | Himachal Pradesh; Uttar Pradesh | 2 |
| PRATAPGARH | Rajasthan; Uttar Pradesh | 2 |


### District names with more than one raw spelling (case or spacing)

_(none)_


### Districts with the fewest years of data

| state | district | n_years | first_year | last_year | rows |
|---|---|---|---|---|---|
| Arunachal Pradesh | NAMSAI | 1 | 2014 | 2014 | 1 |
| Jharkhand | KHUNTI | 1 | 2010 | 2010 | 6 |
| Jharkhand | RAMGARH | 1 | 2010 | 2010 | 6 |
| Madhya Pradesh | AGAR MALWA | 1 | 2013 | 2013 | 28 |
| Maharashtra | MUMBAI | 1 | 1997 | 1997 | 1 |
| Arunachal Pradesh | LONGDING | 2 | 2013 | 2014 | 13 |
| Maharashtra | PALGHAR | 2 | 2011 | 2014 | 11 |
| Meghalaya | NORTH GARO HILLS | 2 | 2013 | 2014 | 57 |
| Meghalaya | SOUTH WEST GARO HILLS | 2 | 2013 | 2014 | 59 |
| Meghalaya | SOUTH WEST KHASI HILLS | 2 | 2013 | 2014 | 35 |
| Meghalaya | WEST JAINTIA HILLS | 2 | 2013 | 2014 | 37 |
| Tripura | GOMATI | 3 | 2012 | 2014 | 61 |
| Tripura | KHOWAI | 3 | 2012 | 2014 | 61 |
| Tripura | SEPAHIJALA | 3 | 2012 | 2014 | 57 |
| Tripura | UNAKOTI | 3 | 2012 | 2014 | 62 |
| Uttar Pradesh | HAPUR | 3 | 2012 | 2014 | 56 |
| Uttar Pradesh | SAMBHAL | 3 | 2012 | 2014 | 83 |
| Uttar Pradesh | SHAMLI | 3 | 2012 | 2014 | 66 |
| Andaman and Nicobar Islands | NORTH AND MIDDLE ANDAMAN | 4 | 2000 | 2010 | 50 |
| Chhattisgarh | BALOD | 4 | 2011 | 2014 | 135 |
| Chhattisgarh | BALODA BAZAR | 4 | 2011 | 2014 | 150 |
| Chhattisgarh | BALRAMPUR | 4 | 2011 | 2014 | 161 |
| Chhattisgarh | BEMETARA | 4 | 2011 | 2014 | 139 |
| Chhattisgarh | GARIYABAND | 4 | 2011 | 2014 | 155 |
| Chhattisgarh | KONDAGAON | 4 | 2011 | 2014 | 145 |

_627 more rows not shown._

## 5. Zero, negative and missing measures

| condition | rows |
|---|---|
| Area IS NULL | 0 |
| Area = 0 | 0 |
| Area < 0 | 0 |
| Production IS NULL | 3,730 |
| Production = 0 | 3,523 |
| Production < 0 | 0 |
| Area = 0 AND Production > 0 | 0 |
| Area > 0 AND Production = 0 | 3,523 |
| Area < 1 ha AND Production > 0 | 10 |


Missing production by year (share of rows):

| year | missing | rows | pct_missing |
|---|---|---|---|
| 1997 | 0 | 8,899 | 0 |
| 1998 | 271 | 11,533 | 2.300 |
| 1999 | 74 | 12,515 | 0.600 |
| 2000 | 105 | 13,658 | 0.800 |
| 2001 | 68 | 13,361 | 0.500 |
| 2002 | 135 | 16,671 | 0.800 |
| 2003 | 148 | 17,287 | 0.900 |
| 2004 | 259 | 14,117 | 1.800 |
| 2005 | 280 | 13,799 | 2 |
| 2006 | 352 | 14,328 | 2.500 |
| 2007 | 257 | 14,526 | 1.800 |
| 2008 | 320 | 14,550 | 2.200 |
| 2009 | 349 | 14,116 | 2.500 |
| 2010 | 272 | 14,065 | 1.900 |
| 2011 | 280 | 14,071 | 2 |
| 2012 | 226 | 13,410 | 1.700 |
| 2013 | 175 | 13,650 | 1.300 |
| 2014 | 158 | 10,973 | 1.400 |
| 2015 | 1 | 562 | 0.200 |

## 6. Crops and implied yield (production ÷ area)

If production were in tonnes for every crop, these ratios would be tonnes per hectare. Ratios far outside the agronomic range point to a different unit. Only rows with area > 0 and production > 0 are used.

| crop | rows | prod_null | districts | p05 | median | p95 | max |
|---|---|---|---|---|---|---|---|
| Sugarcane | 7,921 | 94 | 580 | 3.726 | 53.287 | 107.106 | 88,000 |
| Coconut | 1,985 | 27 | 157 | 1.541 | 43.120 | 13,818 | 38,800 |
| Grapes | 129 | 0 | 81 | 13.556 | 23.948 | 31.360 | 42.928 |
| Banana | 3,209 | 76 | 357 | 6.810 | 22 | 63.660 | 138.421 |
| Cabbage | 205 | 1 | 80 | 7.613 | 18.772 | 63.613 | 67.212 |
| Papaya | 483 | 0 | 186 | 1.620 | 17.872 | 115.690 | 134.143 |
| Pineapple | 247 | 0 | 68 | 5.882 | 14.647 | 26.167 | 32.099 |
| Pome Granet | 66 | 0 | 33 | 10.250 | 13.400 | 14.500 | 16.360 |
| Tapioca | 1,586 | 2 | 158 | 3.651 | 11.450 | 42.165 | 70.516 |
| Potato | 6,931 | 17 | 536 | 3.445 | 10.842 | 25.998 | 213.846 |
| Onion | 7,012 | 28 | 506 | 2.100 | 10.300 | 25.751 | 2,150 |
| Orange | 271 | 0 | 106 | 1.941 | 9.970 | 17.788 | 20.109 |
| Jack Fruit | 112 | 14 | 51 | 0.003 | 9.649 | 11.333 | 11.500 |
| Tomato | 368 | 0 | 163 | 3.148 | 9.642 | 23.128 | 50.205 |
| Colocosia | 11 | 0 | 11 | 9.500 | 9.509 | 9.523 | 9.523 |
| Sapota | 39 | 0 | 13 | 8.172 | 9.407 | 13.205 | 19.884 |
| Jute | 1,453 | 45 | 177 | 1.671 | 9.333 | 17.850 | 22.764 |
| Brinjal | 386 | 0 | 150 | 3.823 | 9.092 | 23.464 | 29.983 |
| Redish | 61 | 0 | 33 | 1.513 | 8.920 | 10.258 | 10.333 |
| Ginger | 241 | 0 | 78 | 5.161 | 8.692 | 11.639 | 20 |
| Cauliflower | 122 | 0 | 65 | 5.540 | 8.600 | 10.256 | 10.499 |
| Sweet potato | 4,198 | 76 | 416 | 2.476 | 8.237 | 16.335 | 38.125 |
| Jute & mesta | 20 | 0 | 4 | 7.445 | 8.020 | 8.789 | 9.071 |
| Carrot | 28 | 0 | 16 | 0.929 | 7.500 | 9.366 | 9.964 |
| Lemon | 39 | 0 | 13 | 5.039 | 7.357 | 17.561 | 18.576 |
| Bottle Gourd | 84 | 0 | 49 | 7 | 7.200 | 10 | 10 |
| Bhindi | 236 | 0 | 120 | 2.625 | 7 | 8.683 | 19.452 |
| Atcanut (Raw) | 20 | 0 | 20 | 3.509 | 6.700 | 8.370 | 8.370 |
| Pome Fruit | 297 | 0 | 154 | 1.897 | 5.564 | 19.015 | 57.140 |
| Bitter Gourd | 92 | 0 | 50 | 5 | 5.374 | 8 | 8 |
| Beans & Mutter(Vegetable) | 167 | 0 | 89 | 1.291 | 5.116 | 8 | 10.729 |
| Mesta | 1,787 | 17 | 224 | 1.100 | 5 | 12.476 | 68 |
| Other Vegetables | 381 | 0 | 193 | 0.740 | 5 | 12.127 | 19.003 |
| Mango | 449 | 0 | 203 | 1.602 | 4.783 | 12.230 | 23.219 |
| Citrus Fruit | 301 | 0 | 156 | 1.040 | 4.747 | 17.352 | 20.892 |
| Other Fresh Fruits | 410 | 0 | 210 | 0.312 | 3.073 | 10.606 | 25.258 |
| Garlic | 3,289 | 64 | 393 | 0.786 | 2.889 | 6.608 | 23.636 |
| Dry ginger | 3,008 | 21 | 373 | 0.824 | 2.492 | 19.500 | 39.065 |
| Tea | 62 | 0 | 18 | 0.104 | 2.286 | 6.079 | 8.765 |
| Turmeric | 4,202 | 34 | 434 | 0.571 | 2 | 6.939 | 25 |
| Rice | 15,104 | 22 | 632 | 0.580 | 1.939 | 3.638 | 223.727 |
| Wheat | 7,899 | 21 | 559 | 0.708 | 1.892 | 4.227 | 7.462 |
| Maize | 13,947 | 160 | 619 | 0.650 | 1.800 | 4.819 | 1,494 |
| Paddy | 479 | 0 | 115 | 0.711 | 1.719 | 4.094 | 5.320 |
| Barley | 4,199 | 83 | 314 | 0.695 | 1.680 | 3.376 | 10 |
| Total foodgrain | 188 | 0 | 125 | 0.206 | 1.470 | 3.077 | 3.682 |
| Arcanut (Processed) | 20 | 0 | 20 | 0.710 | 1.397 | 1.784 | 1.784 |
| Cotton(lint) | 4,518 | 136 | 382 | 0.231 | 1.383 | 4 | 300 |
| Bean | 20 | 0 | 10 | 1.294 | 1.333 | 1.392 | 1.400 |
| Rajmash Kholar | 18 | 0 | 9 | 1.208 | 1.252 | 1.281 | 1.290 |
| Arecanut | 1,577 | 39 | 130 | 0.442 | 1.198 | 8.140 | 19.300 |
| Rubber | 29 | 0 | 15 | 0.842 | 1.187 | 1.419 | 1.488 |
| Tobacco | 2,698 | 61 | 290 | 0.348 | 1.123 | 6 | 8 |
| Ricebean (nagadal) | 10 | 0 | 10 | 1.086 | 1.110 | 1.132 | 1.133 |
| Ragi | 4,145 | 29 | 315 | 0.278 | 1.068 | 2.448 | 9.750 |
| Groundnut | 8,834 | 64 | 490 | 0.483 | 1.046 | 2.268 | 49 |
| Bajra | 5,427 | 48 | 420 | 0.351 | 1.035 | 2.396 | 15.730 |
| Jobster | 9 | 0 | 9 | 0.960 | 1 | 1.062 | 1.071 |
| Varagu | 58 | 0 | 26 | 0.529 | 1 | 1.421 | 1.920 |
| Soyabean | 3,212 | 31 | 337 | 0.415 | 1 | 1.815 | 11.444 |
| Oilseeds total | 426 | 0 | 136 | 0.500 | 0.978 | 1.510 | 2.754 |
| Jowar | 7,065 | 75 | 429 | 0.313 | 0.967 | 2.115 | 14.569 |
| Drum Stick | 112 | 0 | 43 | 0.348 | 0.963 | 1.829 | 2.052 |
| Peas & beans (Pulses) | 4,524 | 77 | 414 | 0.325 | 0.961 | 4.113 | 13.589 |
| Dry chillies | 6,489 | 68 | 520 | 0.346 | 0.920 | 3.731 | 24.823 |
| Kapas | 12 | 0 | 8 | 0.268 | 0.912 | 1.172 | 1.282 |
| Guar seed | 1,295 | 38 | 183 | 0.073 | 0.816 | 1.003 | 40 |
| Other Cereals & Millets | 628 | 20 | 112 | 0.250 | 0.816 | 1.426 | 4 |
| Cond-spcs other | 18 | 0 | 10 | 0.367 | 0.816 | 1.207 | 1.245 |
| Lentil | 31 | 0 | 22 | 0.517 | 0.810 | 0.843 | 0.848 |
| Gram | 7,361 | 134 | 562 | 0.338 | 0.806 | 1.442 | 13.083 |
| Sunflower | 5,571 | 88 | 429 | 0.280 | 0.800 | 1.958 | 70 |
| Khesari | 1,360 | 5 | 116 | 0.367 | 0.769 | 1.326 | 2.610 |
| Blackgram | 118 | 19 | 77 | 0.537 | 0.742 | 0.875 | 1.019 |
| Coffee | 6 | 0 | 3 | 0.527 | 0.740 | 0.798 | 0.802 |
| Arhar/Tur | 7,578 | 102 | 566 | 0.253 | 0.732 | 1.555 | 8 |
| Rapeseed &Mustard | 7,592 | 59 | 594 | 0.154 | 0.717 | 1.539 | 8.542 |
| Korra | 126 | 0 | 33 | 0.249 | 0.708 | 1.065 | 1.267 |
| Masoor | 4,224 | 72 | 405 | 0.288 | 0.683 | 1.243 | 3.571 |
| Pulses total | 266 | 0 | 133 | 0.007 | 0.663 | 1.181 | 3 |
| Black pepper | 934 | 30 | 96 | 0.134 | 0.623 | 3.356 | 9.989 |
| Turnip | 8 | 0 | 5 | 0.396 | 0.619 | 0.797 | 0.800 |
| Small millets | 4,652 | 59 | 460 | 0.167 | 0.600 | 1.238 | 21.667 |
| Perilla | 9 | 0 | 9 | 0.546 | 0.600 | 0.623 | 0.625 |
| Other  Rabi pulses | 3,180 | 95 | 487 | 0.116 | 0.542 | 1.257 | 22.707 |
| Samai | 87 | 0 | 31 | 0.211 | 0.529 | 0.945 | 1 |
| Castor seed | 3,376 | 106 | 338 | 0.189 | 0.500 | 1.985 | 7.500 |
| Sannhamp | 2,395 | 212 | 310 | 0.200 | 0.500 | 4.569 | 55.550 |
| Safflower | 1,335 | 30 | 184 | 0.184 | 0.500 | 1 | 2.800 |
| other oilseeds | 633 | 39 | 157 | 0.200 | 0.500 | 12.598 | 32.575 |
| Coriander | 3,369 | 56 | 353 | 0.119 | 0.480 | 1.096 | 7.059 |
| Cashewnut Raw | 35 | 0 | 35 | 0.172 | 0.467 | 0.957 | 1.026 |
| Urad | 9,850 | 140 | 542 | 0.162 | 0.463 | 0.925 | 10 |
| Linseed | 4,405 | 54 | 372 | 0.195 | 0.462 | 1 | 5.091 |
| Other Kharif pulses | 3,659 | 110 | 496 | 0.124 | 0.450 | 1.005 | 12.667 |
| Moong(Green Gram) | 10,318 | 212 | 554 | 0.137 | 0.423 | 0.917 | 8 |
| Horse-gram | 3,902 | 79 | 260 | 0.187 | 0.400 | 0.952 | 3.103 |
| Cashewnut | 1,081 | 13 | 103 | 0.177 | 0.397 | 1.030 | 9,801 |
| Cowpea(Lobia) | 587 | 42 | 104 | 0.200 | 0.371 | 1.189 | 3.250 |
| Sesamum | 9,046 | 225 | 575 | 0.103 | 0.333 | 0.885 | 235 |
| Moth | 878 | 92 | 144 | 0.042 | 0.333 | 1 | 1 |
| Niger seed | 2,070 | 52 | 195 | 0.127 | 0.289 | 0.642 | 71 |
| other misc. pulses | 70 | 0 | 60 | 0.000 | 0.187 | 0.624 | 1.028 |
| Cashewnut Processed | 21 | 0 | 21 | 0.036 | 0.114 | 0.157 | 0.200 |
| Cardamom | 427 | 75 | 49 | 0.014 | 0.083 | 0.250 | 2.873 |
| Yam | 36 | 0 | 21 |  |  |  |  |
| Ber | 11 | 0 | 7 |  |  |  |  |
| Other Dry Fruit | 1 | 0 | 1 |  |  |  |  |
| Peach | 4 | 0 | 2 |  |  |  |  |
| Ash Gourd | 44 | 0 | 27 |  |  |  |  |
| Other Citrus Fruit | 69 | 0 | 43 |  |  |  |  |
| Snak Guard | 82 | 0 | 43 |  |  |  |  |
| Litchi | 6 | 0 | 5 |  |  |  |  |
| Pump Kin | 93 | 42 | 43 |  |  |  |  |
| Plums | 6 | 0 | 4 |  |  |  |  |
| Peas  (vegetable) | 11 | 0 | 8 |  |  |  |  |
| Ribed Guard | 38 | 0 | 22 |  |  |  |  |
| Water Melon | 85 | 0 | 62 |  |  |  |  |
| Beet Root | 16 | 0 | 10 |  |  |  |  |
| Apple | 4 | 0 | 2 |  |  |  |  |
| Cucumber | 93 | 0 | 50 |  |  |  |  |
| other fibres | 10 | 0 | 10 |  |  |  |  |
| Lab-Lab | 48 | 0 | 26 |  |  |  |  |
| Pear | 6 | 0 | 4 |  |  |  |  |


### Crop names with more than one raw spelling

_(none)_

## 7. Duplicates

| kind | extra_rows | groups |
|---|---|---|
| exact duplicate raw rows | 0 | 0 |

| kind | extra_rows | groups |
|---|---|---|
| natural key (state, district, year, season, crop) after trim + upper | 0 | 0 |


Examples of natural-key duplicates:

_(none)_

## 8. 'Whole Year' rows alongside seasonal rows

A district-crop-year with both a 'Whole Year' row and a seasonal row may count the same area twice if the two are summed.

| district_crop_years | with_whole_year | whole_year_and_seasonal |
|---|---|---|
| 214206 | 57305 | 362 |


Crops most often reported both ways:

| crop | district_crop_years_both |
|---|---|
| Banana | 89 |
| Small millets | 58 |
| Sugarcane | 29 |
| Rice | 26 |
| Onion | 24 |
| Castor seed | 18 |
| Sweet potato | 17 |
| Dry ginger | 15 |
| Total foodgrain | 13 |
| Pulses total | 13 |
| Cashewnut | 12 |
| Ginger | 10 |
| Tobacco | 8 |
| Sesamum | 8 |
| Coriander | 6 |

_8 more rows not shown._


Is the 'Whole Year' row the sum of the seasonal rows? (area within 1 ha, production within 1 unit)

| overlapping_groups | area_equals_sum | area_and_production_equal_sum |
|---|---|---|
| 362 | 251 | 243 |


By state and year:

| state | year | groups | area_equals_sum |
|---|---|---|---|
| Tamil Nadu | 1997 | 66 | 1 |
| Uttarakhand | 2014 | 49 | 42 |
| Andhra Pradesh | 2013 | 48 | 48 |
| Assam | 2009 | 27 | 27 |
| Assam | 2010 | 27 | 27 |
| Maharashtra | 2008 | 27 | 27 |
| Tamil Nadu | 2008 | 23 | 12 |
| Tamil Nadu | 2007 | 23 | 19 |
| Andhra Pradesh | 2014 | 13 | 13 |
| Bihar | 2004 | 12 | 10 |
| Manipur | 2006 | 11 | 0 |
| Telangana | 2013 | 8 | 8 |
| Kerala | 2012 | 8 | 8 |
| Meghalaya | 2004 | 7 | 7 |
| Chhattisgarh | 2013 | 4 | 0 |

_6 more rows not shown._

## 9. Length of yield series per district, crop and season

Number of years with a usable yield (area > 0 and production > 0). Short series give unreliable insurance averages.

| years_of_data | series |
|---|---|
| 1-4 | 13,308 |
| 5-9 | 5,704 |
| 10-14 | 5,699 |
| 15+ | 6,395 |

## 10. Rice, 2010–2014

| year | season | rows | prod_null | median_t_per_ha | max_t_per_ha |
|---|---|---|---|---|---|
| 2010 | Autumn | 124 | 0 | 1.212 | 2.962 |
| 2010 | Kharif | 390 | 1 | 2.051 | 5.344 |
| 2010 | Rabi | 53 | 1 | 2.797 | 5.631 |
| 2010 | Summer | 165 | 1 | 2.388 | 4.149 |
| 2010 | Winter | 134 | 0 | 1.796 | 3.043 |
| 2011 | Autumn | 122 | 0 | 1.500 | 3.063 |
| 2011 | Kharif | 371 | 1 | 2.229 | 5.423 |
| 2011 | Rabi | 49 | 0 | 2.471 | 4.406 |
| 2011 | Summer | 174 | 0 | 2.500 | 4.323 |
| 2011 | Winter | 134 | 0 | 2.034 | 4.328 |
| 2012 | Autumn | 119 | 0 | 1.797 | 3.321 |
| 2012 | Kharif | 367 | 0 | 2.334 | 6.640 |
| 2012 | Rabi | 42 | 0 | 2.532 | 4.530 |
| 2012 | Summer | 182 | 2 | 2.475 | 4.692 |
| 2012 | Winter | 134 | 0 | 2.262 | 4.682 |
| 2013 | Autumn | 120 | 0 | 1.540 | 3.248 |
| 2013 | Kharif | 340 | 1 | 2.303 | 6.084 |
| 2013 | Rabi | 43 | 0 | 2.730 | 5.571 |
| 2013 | Summer | 166 | 0 | 2.688 | 6 |
| 2013 | Winter | 134 | 0 | 2.111 | 3.937 |
| 2014 | Autumn | 122 | 0 | 1.831 | 3.361 |
| 2014 | Kharif | 279 | 1 | 2.223 | 4.727 |
| 2014 | Rabi | 44 | 0 | 2.774 | 5.245 |
| 2014 | Summer | 159 | 0 | 2.666 | 4.143 |
| 2014 | Whole Year | 26 | 0 | 2.445 | 4.025 |
| 2014 | Winter | 138 | 0 | 2.305 | 4.398 |

## 11. Implied yield by state for crops with suspected non-tonne units

data.gov.in reports coconut in nuts and cotton/jute/mesta in bales. A state-level median far from the others suggests that state used a different unit.

| crop | state | rows | median_ratio | min_ratio | max_ratio |
|---|---|---|---|---|---|
| Coconut | Dadra and Nagar Haveli | 9 | 2.500 | 2.497 | 370 |
| Coconut | Mizoram | 2 | 2.596 | 2.500 | 2.692 |
| Coconut | Karnataka | 479 | 5.536 | 1.891 | 50.820 |
| Coconut | Tamil Nadu | 291 | 10.293 | 0.013 | 24,415 |
| Coconut | West Bengal | 216 | 14.225 | 2 | 38,800 |
| Coconut | Andaman and Nicobar Islands | 18 | 3,749 | 2,848 | 4,897 |
| Coconut | Goa | 12 | 4,930 | 0.049 | 4,995 |
| Coconut | Assam | 400 | 5,257 | 0.495 | 28,334 |
| Coconut | Kerala | 252 | 6,306 | 2.463 | 11,052 |
| Coconut | Andhra Pradesh | 169 | 10,282 | 3,404 | 33,089 |
| Coconut | Telangana | 52 | 11,105 | 15.665 | 14,606 |
| Coconut | Puducherry | 57 | 11,336 | 3,000 | 19,793 |
| Cotton(lint) | Uttar Pradesh | 221 | 0.238 | 0.077 | 3 |
| Cotton(lint) | Manipur | 8 | 0.333 | 0.333 | 1 |
| Cotton(lint) | Assam | 423 | 0.444 | 0.200 | 1 |
| Cotton(lint) | Rajasthan | 394 | 0.494 | 0.061 | 3.676 |
| Cotton(lint) | Himachal Pradesh | 25 | 0.500 | 0.200 | 1 |
| Cotton(lint) | Jammu and Kashmir | 16 | 0.500 | 0.100 | 0.515 |
| Cotton(lint) | Nagaland | 61 | 0.750 | 0.038 | 5.889 |
| Cotton(lint) | Madhya Pradesh | 314 | 0.800 | 0.077 | 8.866 |
| Cotton(lint) | Meghalaya | 58 | 0.917 | 0.694 | 1.414 |
| Cotton(lint) | Puducherry | 33 | 1 | 0.368 | 5.462 |
| Cotton(lint) | Mizoram | 56 | 1.207 | 0.029 | 6.729 |
| Cotton(lint) | Chhattisgarh | 49 | 1.316 | 0.068 | 3.529 |
| Cotton(lint) | Maharashtra | 465 | 1.353 | 0.154 | 300 |
| Cotton(lint) | Tripura | 80 | 1.406 | 0.227 | 1.672 |
| Cotton(lint) | Odisha | 29 | 1.471 | 0.100 | 3.385 |
| Cotton(lint) | Kerala | 12 | 1.610 | 1.300 | 1.614 |
| Cotton(lint) | Karnataka | 449 | 1.716 | 0.176 | 5.700 |
| Cotton(lint) | Telangana | 153 | 1.724 | 0.459 | 3.483 |
| Cotton(lint) | Tamil Nadu | 510 | 2.001 | 0.122 | 6.212 |
| Cotton(lint) | Andhra Pradesh | 245 | 2.018 | 0.163 | 5.227 |
| Cotton(lint) | Bihar | 2 | 2.023 | 2 | 2.047 |
| Cotton(lint) | West Bengal | 59 | 2.300 | 0.280 | 8 |
| Cotton(lint) | Haryana | 175 | 2.415 | 0.723 | 7.067 |
| Cotton(lint) | Gujarat | 327 | 2.583 | 0.388 | 6.887 |
| Cotton(lint) | Punjab | 186 | 3 | 0.400 | 6 |
| Jute | Uttar Pradesh | 11 | 0.812 | 0.500 | 1 |
| Jute | Nagaland | 70 | 1.891 | 0.623 | 13.571 |
| Jute | Madhya Pradesh | 40 | 1.989 | 0.923 | 3.219 |
| Jute | Manipur | 3 | 2 | 2 | 2 |
| Jute | Odisha | 163 | 6.251 | 0.274 | 15 |
| Jute | Meghalaya | 58 | 8.081 | 2.899 | 11.511 |
| Jute | Tripura | 60 | 8.294 | 6.610 | 9.107 |
| Jute | Bihar | 244 | 8.360 | 0.600 | 21.533 |
| Jute | Assam | 454 | 9.687 | 0.741 | 17.067 |
| Jute | West Bengal | 305 | 14.451 | 7.442 | 22.764 |
| Jute & mesta | Tripura | 20 | 8.020 | 7.395 | 9.071 |
| Kapas | Manipur | 1 | 0.400 | 0.400 | 0.400 |
| Kapas | Mizoram | 8 | 0.771 | 0.106 | 1.081 |
| Kapas | Meghalaya | 3 | 0.917 | 0.907 | 1.282 |
| Mesta | Rajasthan | 6 | 0.500 | 0.091 | 1 |
| Mesta | Nagaland | 66 | 1.131 | 0.800 | 2.053 |
| Mesta | Karnataka | 91 | 1.500 | 0.720 | 3 |
| Mesta | Madhya Pradesh | 80 | 1.500 | 0.216 | 3.857 |
| Mesta | Chhattisgarh | 236 | 2 | 0.333 | 3.113 |
| Mesta | Odisha | 52 | 3.443 | 2.056 | 6.951 |
| Mesta | Meghalaya | 58 | 4.589 | 4.388 | 6.423 |
| Mesta | Tamil Nadu | 14 | 4.668 | 4 | 4.750 |
| Mesta | Assam | 406 | 4.811 | 0.138 | 17.333 |
| Mesta | Bihar | 368 | 7.192 | 0.690 | 68 |
| Mesta | Tripura | 60 | 7.926 | 6.109 | 9.322 |
| Mesta | Andhra Pradesh | 86 | 8.350 | 5.617 | 9.806 |
| Mesta | Telangana | 37 | 8.515 | 3 | 9.167 |
| Mesta | West Bengal | 209 | 9.696 | 0.265 | 17.287 |
| Sannhamp | Karnataka | 62 | 0.248 | 0.167 | 1 |
| Sannhamp | Uttarakhand | 1 | 0.315 | 0.315 | 0.315 |
| Sannhamp | Uttar Pradesh | 492 | 0.316 | 0.143 | 1 |
| Sannhamp | Chhattisgarh | 250 | 0.333 | 0.034 | 6 |
| Sannhamp | Himachal Pradesh | 12 | 0.461 | 0.176 | 1 |
| Sannhamp | Rajasthan | 259 | 0.471 | 0.010 | 30 |
| Sannhamp | Jammu and Kashmir | 28 | 0.500 | 0.050 | 1.050 |
| Sannhamp | Haryana | 17 | 0.532 | 0.250 | 1.639 |
| Sannhamp | Dadra and Nagar Haveli | 13 | 0.597 | 0.583 | 0.730 |
| Sannhamp | Tamil Nadu | 32 | 0.729 | 0.667 | 1 |
| Sannhamp | Bihar | 310 | 0.804 | 0.250 | 55.550 |
| Sannhamp | Madhya Pradesh | 488 | 1.639 | 0.167 | 14 |
| Sannhamp | Odisha | 40 | 3.501 | 1.941 | 8.724 |
| Sannhamp | West Bengal | 137 | 4.878 | 2.356 | 7.923 |

## 12. Production = 0 with area > 0

Crops where no row in any state has production > 0 (production is never really reported):

| crop | rows | prod_null | prod_zero |
|---|---|---|---|
| Cucumber | 93 | 0 | 93 |
| Pump Kin | 93 | 42 | 51 |
| Water Melon | 85 | 0 | 85 |
| Snak Guard | 82 | 0 | 82 |
| Other Citrus Fruit | 69 | 0 | 69 |
| Lab-Lab | 48 | 0 | 48 |
| Ash Gourd | 44 | 0 | 44 |
| Ribed Guard | 38 | 0 | 38 |
| Yam | 36 | 0 | 36 |
| Beet Root | 16 | 0 | 16 |
| Ber | 11 | 0 | 11 |
| Peas  (vegetable) | 11 | 0 | 11 |
| other fibres | 10 | 0 | 10 |
| Pear | 6 | 0 | 6 |
| Plums | 6 | 0 | 6 |
| Litchi | 6 | 0 | 6 |
| Apple | 4 | 0 | 4 |
| Peach | 4 | 0 | 4 |
| Other Dry Fruit | 1 | 0 | 1 |


Zero-production rows by state and year (top 15):

| state | year | zero_prod_rows | rows |
|---|---|---|---|
| Madhya Pradesh | 2003 | 573 | 2,029 |
| Madhya Pradesh | 2002 | 475 | 1,754 |
| Tamil Nadu | 2003 | 455 | 1,487 |
| Tamil Nadu | 2002 | 425 | 1,424 |
| Rajasthan | 2003 | 184 | 1,126 |
| Rajasthan | 2002 | 169 | 1,050 |
| Haryana | 2000 | 138 | 381 |
| Haryana | 2001 | 136 | 374 |
| Haryana | 2002 | 132 | 392 |
| Haryana | 2003 | 130 | 416 |
| Kerala | 2002 | 97 | 419 |
| Haryana | 1999 | 97 | 345 |
| Kerala | 2003 | 86 | 375 |
| Andhra Pradesh | 2002 | 53 | 716 |
| Andhra Pradesh | 2003 | 46 | 721 |

_44 more rows not shown._

## 13. Aggregate and overlapping crop categories

| crop | rows | states | first_year | last_year |
|---|---|---|---|---|
| Oilseeds total | 426 | 9 | 1997 | 2014 |
| Paddy | 479 | 5 | 1997 | 2014 |
| Pulses total | 266 | 8 | 1997 | 2014 |
| Rice | 15,104 | 33 | 1997 | 2015 |
| Total foodgrain | 188 | 6 | 1997 | 2014 |

| district_years_with_both_rice_and_paddy |
|---|
| 134 |

## 14. Highest implied yields for Rice, Wheat, Maize and Sugarcane

| _row_id | crop | state | district | year | season | area | production | ratio |
|---|---|---|---|---|---|---|---|---|
| 132,623 | Maize | Maharashtra | NASHIK | 1997 | Autumn | 1 | 1,494 | 1,494 |
| 129,684 | Maize | Maharashtra | JALGAON | 1997 | Autumn | 3 | 3,980 | 1,327 |
| 134,021 | Maize | Maharashtra | PUNE | 1997 | Autumn | 4 | 4,570 | 1,142 |
| 133,082 | Maize | Maharashtra | OSMANABAD | 1997 | Autumn | 5 | 5,635 | 1,127 |
| 125,192 | Maize | Maharashtra | AHMEDNAGAR | 1997 | Autumn | 1 | 1,113 | 1,113 |
| 130,529 | Rice | Maharashtra | KOLHAPUR | 1997 | Kharif | 1,100 | 246,100 | 223.727 |
| 177,020 | Rice | Sikkim | EAST DISTRICT | 2004 | Kharif | 630 | 9,570 | 15.190 |
| 177,577 | Rice | Sikkim | WEST DISTRICT | 2006 | Kharif | 550 | 8,350 | 15.182 |
| 177,567 | Rice | Sikkim | WEST DISTRICT | 2005 | Kharif | 550 | 8,320 | 15.127 |
| 76,461 | Rice | Jharkhand | PAKUR | 2002 | Autumn | 61.810 | 649.450 | 10.507 |
| 163,867 | Sugarcane | Punjab | PATIALA | 2011 | Whole Year | 3 | 264,000 | 88,000 |
| 164,317 | Sugarcane | Punjab | SANGRUR | 2011 | Whole Year | 2 | 163,000 | 81,500 |
| 163,004 | Sugarcane | Punjab | LUDHIANA | 2011 | Whole Year | 2 | 161,000 | 80,500 |
| 161,949 | Sugarcane | Punjab | FATEHGARH SAHIB | 2011 | Whole Year | 2 | 151,000 | 75,500 |
| 164,039 | Sugarcane | Punjab | RUPNAGAR | 2011 | Whole Year | 3 | 224,000 | 74,667 |
| 163,328 | Wheat | Punjab | MOGA | 2008 | Rabi | 117,000 | 873,000 | 7.462 |
| 68,543 | Wheat | Haryana | KARNAL | 2011 | Rabi | 171,771 | 975,000 | 5.676 |
| 69,935 | Wheat | Haryana | PANIPAT | 2011 | Rabi | 86,807 | 483,000 | 5.564 |
| 71,125 | Wheat | Haryana | SONIPAT | 2011 | Rabi | 162,264 | 894,000 | 5.510 |
| 164,341 | Wheat | Punjab | SANGRUR | 2013 | Rabi | 285,000 | 1,567,000 | 5.498 |
