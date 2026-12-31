from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from pula.geo import Alias, assign_states, compact_key, load_district_aliases, match_districts


def _crop(rows):
    return pd.DataFrame(rows, columns=["district_id", "state_key", "district_key"])


def _polys(rows):
    return pd.DataFrame(rows, columns=["shape_id", "shape_key", "boundary_state_key"])


POLYS = _polys([
    ("p1", "AURANGABAD", "BIHAR"),
    ("p2", "AURANGABAD", "MAHARASHTRA"),
    ("p3", "KUSHINAGAR", "UTTAR PRADESH"),
    ("p4", "HARDWAR", "UTTARAKHAND"),
    ("p5", "HUGLI", "WEST BENGAL"),
    ("p6", "WARANGAL R", "TELANGANA"),
    ("p7", "WARANGAL U", "TELANGANA"),
    ("p8", "KARGIL", "LADAKH"),
    ("p9", "ETAH", "UTTAR PRADESH"),
    ("p10", "ETAWAH", "UTTAR PRADESH"),
])


def _by_district(result):
    return result.matches.groupby("district_id")["shape_id"].apply(sorted).to_dict()


def test_same_name_in_two_states_matches_within_its_own_state():
    crop = _crop([(1, "BIHAR", "AURANGABAD"), (2, "MAHARASHTRA", "AURANGABAD")])
    assert _by_district(match_districts(crop, POLYS, {}, {})) == {1: ["p1"], 2: ["p2"]}


def test_exact_normalised_and_fuzzy_methods():
    crop = _crop([(1, "UTTAR PRADESH", "KUSHI NAGAR"), (2, "UTTARAKHAND", "HARIDWAR"), (3, "UTTAR PRADESH", "ETAH")])
    m = match_districts(crop, POLYS, {}, {}).matches.set_index("district_id")
    assert m.loc[1, "match_method"] == "normalised"
    assert m.loc[2, "match_method"] == "fuzzy" and m.loc[2, "match_score"] >= 85
    assert m.loc[3, "shape_id"] == "p9" and m.loc[3, "match_method"] == "exact"


def test_fuzzy_never_takes_a_polygon_claimed_by_an_exact_match():
    # ETAWAH exists exactly; a misspelt second district must not steal it.
    crop = _crop([(1, "UTTAR PRADESH", "ETAWAH"), (2, "UTTAR PRADESH", "ETAWA")])
    result = match_districts(crop, POLYS, {}, {})
    assert _by_district(result) == {1: ["p10"]}
    assert result.unmatched.set_index("district_id").loc[2, "reason"] == "candidate_already_claimed"


def test_unknown_names_and_states_are_reported_not_guessed():
    crop = _crop([(1, "WEST BENGAL", "HOOGHLY"), (2, "ATLANTIS", "X")])
    result = match_districts(crop, POLYS, {}, {})
    reasons = result.unmatched.set_index("district_id")["reason"].to_dict()
    assert reasons == {1: "below_fuzzy_threshold", 2: "state_not_matched"}
    assert result.matches.empty


def test_aliases_rename_split_and_cross_state():
    crop = _crop([(1, "WEST BENGAL", "HOOGHLY"), (2, "TELANGANA", "WARANGAL"), (3, "JAMMU AND KASHMIR", "KARGIL")])
    aliases = {
        ("WEST BENGAL", "HOOGHLY"): [Alias(None, "HUGLI", "renamed_or_spelling")],
        ("TELANGANA", "WARANGAL"): [Alias(None, "WARANGAL R", "split_after_data_period"),
                                   Alias(None, "WARANGAL U", "split_after_data_period")],
        ("JAMMU AND KASHMIR", "KARGIL"): [Alias("LADAKH", "KARGIL", "moved_to_another_state")],
    }
    result = match_districts(crop, POLYS, {}, aliases)
    assert _by_district(result) == {1: ["p5"], 2: ["p6", "p7"], 3: ["p8"]}
    methods = result.matches.groupby("district_id")["match_method"].first().to_dict()
    assert methods == {1: "alias", 2: "alias_split", 3: "alias"}


def test_two_aliases_to_one_polygon_fail_loudly():
    crop = _crop([(1, "WEST BENGAL", "HOOGHLY"), (2, "WEST BENGAL", "HUGLY")])
    aliases = {
        ("WEST BENGAL", "HOOGHLY"): [Alias(None, "HUGLI", "renamed_or_spelling")],
        ("WEST BENGAL", "HUGLY"): [Alias(None, "HUGLI", "renamed_or_spelling")],
    }
    with pytest.raises(ValueError, match="aliased to two districts"):
        match_districts(crop, POLYS, {}, aliases)


def test_alias_taking_another_districts_exact_match_fails_loudly():
    # ETAWAH matches "ETAWAH" exactly; a wrong alias sends ETAH there too.
    crop = _crop([(1, "UTTAR PRADESH", "ETAH"), (2, "UTTAR PRADESH", "ETAWAH")])
    aliases = {("UTTAR PRADESH", "ETAH"): [Alias(None, "ETAWAH", "renamed_or_spelling")]}
    with pytest.raises(ValueError, match="matches by name"):
        match_districts(crop, POLYS, {}, aliases)


def test_fuzzy_match_to_a_name_shared_by_two_polygons_is_ambiguous():
    polys = _polys([("p1", "RAIGARH", "MAHARASHTRA"), ("p2", "RAIGARH", "MAHARASHTRA")])
    crop = _crop([(1, "MAHARASHTRA", "RAIGARHH")])
    result = match_districts(crop, polys, {}, {})
    assert result.matches.empty
    assert result.unmatched.iloc[0]["reason"] == "ambiguous_multiple_candidates"


def test_alias_to_missing_polygon_fails_loudly():
    crop = _crop([(1, "WEST BENGAL", "HOOGHLY")])
    with pytest.raises(ValueError, match="does not identify one polygon"):
        match_districts(crop, POLYS, {}, {("WEST BENGAL", "HOOGHLY"): [Alias(None, "NOWHERE", "renamed_or_spelling")]})


def test_state_alias():
    polys = _polys([("p1", "NICOBARS", "ANDAMAN AND NICOBAR")])
    crop = _crop([(1, "ANDAMAN AND NICOBAR ISLANDS", "NICOBARS")])
    assert _by_district(match_districts(crop, polys, {"ANDAMAN AND NICOBAR ISLANDS": "ANDAMAN AND NICOBAR"}, {})) == {1: ["p1"]}


def test_compact_key():
    assert compact_key("BANAS KANTHA") == compact_key("BANASKANTHA") == "BANASKANTHA"
    assert compact_key("EAST DISTRICT") == "EAST"


def test_shipped_alias_seed_loads_and_has_known_splits():
    aliases = load_district_aliases()
    assert len(aliases[("TELANGANA", "WARANGAL")]) == 2
    assert aliases[("JAMMU AND KASHMIR", "KARGIL")][0].boundary_state_key == "LADAKH"


def test_assign_states_uses_a_point_inside_each_polygon():
    adm1 = gpd.GeoDataFrame(
        {"boundary_state": ["A", "B"], "boundary_state_key": ["A", "B"]},
        geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10)], crs="EPSG:4326",
    )
    adm2 = gpd.GeoDataFrame(
        {"shapeID": ["d1", "d2"], "shapeName": ["West ", "East"]},
        geometry=[box(1, 1, 4, 4), box(12, 2, 19, 9)], crs="EPSG:4326",
    )
    out = assign_states(adm1, adm2).set_index("shape_id")
    assert out.loc["d1", "boundary_state"] == "A" and out.loc["d2", "boundary_state"] == "B"
    assert out.loc["d1", "shape_key"] == "WEST"
