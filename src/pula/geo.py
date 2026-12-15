"""Attach crop-data districts to geoBoundaries district polygons.

Steps:
  1. Load ADM1 (states) and ADM2 (districts); repair any invalid geometry.
  2. ADM2 has no parent-state field, so each district polygon gets the state
     whose polygon contains its representative point.
  3. Crop-data states are matched to ADM1 states (normalised name, then
     sql/seeds/state_alias.csv).
  4. Crop-data districts are matched to polygons:
       a. the reviewed alias seed sql/seeds/district_alias.csv (may point to a
          polygon in another state, or to several polygons for a split);
       b. within the same state: exact normalised name;
       c. same name ignoring spaces and the word DISTRICT;
       d. fuzzy (rapidfuzz token_sort_ratio >= 85) on polygons not yet claimed.
     A polygon can belong to at most one crop district.

Matching runs twice: without the alias seed (the automatic match rate and its
failures, reported in unmatched_districts.csv) and with it (the final match).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import duckdb
import geopandas as gpd
import pandas as pd
from rapidfuzz import fuzz, process

from pula import config
from pula.names import normalise_name

log = logging.getLogger(__name__)

SEEDS_DIR = config.SQL_DIR / "seeds"
FUZZY_THRESHOLD = 85   # rapidfuzz token_sort_ratio, 0-100
AMBIGUITY_MARGIN = 3   # top two fuzzy candidates closer than this -> ambiguous

# How to resolve each type of failure. Reasons in the first group are assigned
# by a reviewer in district_alias.csv; the second group comes from the matcher.
RESOLUTIONS = {
    "renamed_or_spelling": (
        "Resolved with a reviewed alias in sql/seeds/district_alias.csv. In production, match on LGD district "
        "codes (lgdirectory.gov.in) instead of names so renames cannot break the join."
    ),
    "split_after_data_period": (
        "Resolved by mapping the district to the union of its successor polygons (several alias rows). Needed "
        "whenever no successor kept the parent's name; LGD records the parent-child history."
    ),
    "moved_to_another_state": (
        "Resolved with an alias that names the polygon's current state. State reorganisations (Ladakh 2019, "
        "Telangana 2014) mean the state cannot be assumed fixed; LGD codes avoid this."
    ),
    "boundary_state_assignment_error": (
        "Resolved with a cross-state alias. Root cause is in the boundary files (an ADM1 polygon covers an "
        "enclave of another state); report it upstream, or assign ADM2 polygons to states by largest overlap."
    ),
    "state_not_matched": "Add the state to sql/seeds/state_alias.csv after checking the official name.",
    "below_fuzzy_threshold": (
        "Check the best candidate against LGD; if it is the same district, add it to sql/seeds/district_alias.csv. "
        "If no polygon fits, the district was abolished or merged and needs a historical boundary."
    ),
    "ambiguous_multiple_candidates": (
        "Several polygons are similar or share the name (often a split). Choose them from LGD and record them in "
        "sql/seeds/district_alias.csv."
    ),
    "candidate_already_claimed": (
        "The closest polygon already belongs to another crop district, which usually means a split or a merge. "
        "Map both explicitly in sql/seeds/district_alias.csv or combine the two series."
    ),
}
ALIAS_REASONS = {"renamed_or_spelling", "split_after_data_period", "moved_to_another_state",
                 "boundary_state_assignment_error"}


# --------------------------------------------------------------------------- names


def compact_key(key: str | None) -> str | None:
    """Normalised key without the word DISTRICT and without spaces ('BANAS KANTHA' -> 'BANASKANTHA')."""
    if key is None:
        return None
    return re.sub(r"\bDISTRICT\b", "", key).replace(" ", "") or None


def fuzzy_key(key: str) -> str:
    return " ".join(re.sub(r"\bDISTRICT\b", "", key).split())


# --------------------------------------------------------------------------- seeds


@dataclass(frozen=True)
class Alias:
    boundary_state_key: str | None  # None = same state as the crop district
    boundary_key: str
    reason: str


def load_state_aliases(path: Path = SEEDS_DIR / "state_alias.csv") -> dict[str, str]:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    out = {normalise_name(r.crop_state): normalise_name(r.boundary_state) for r in df.itertuples()}
    if len(out) != len(df):
        raise ValueError(f"{path.name}: a crop state is listed twice")
    return out


def load_district_aliases(path: Path = SEEDS_DIR / "district_alias.csv") -> dict[tuple[str, str], list[Alias]]:
    """(state key, crop district key) -> one or more target polygons. Several rows = a split."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    bad = sorted(set(df["reason"]) - ALIAS_REASONS)
    if bad:
        raise ValueError(f"{path.name}: unknown reason(s) {bad}; use one of {sorted(ALIAS_REASONS)}")
    out: dict[tuple[str, str], list[Alias]] = {}
    for r in df.itertuples():
        key = (normalise_name(r.state), normalise_name(r.crop_district))
        out.setdefault(key, []).append(
            Alias(normalise_name(r.boundary_state) if r.boundary_state else None, normalise_name(r.boundary_district), r.reason)
        )
    return out


# --------------------------------------------------------------------------- boundaries


def load_boundaries(adm1_path: Path | None = None, adm2_path: Path | None = None) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Load ADM1 and ADM2, repair invalid geometries and give each ADM2 polygon its state."""
    adm1 = gpd.read_file(adm1_path or config.boundary_path("ADM1"))
    adm2 = gpd.read_file(adm2_path or config.boundary_path("ADM2"))
    for name, gdf in (("ADM1", adm1), ("ADM2", adm2)):
        if gdf.crs is None or gdf.crs.to_epsg() != 4326:
            raise ValueError(f"{name}: expected EPSG:4326, got {gdf.crs}")
        invalid = ~gdf.is_valid
        if invalid.any():
            log.warning("%s: repairing %d invalid geometries", name, int(invalid.sum()))
            gdf.loc[invalid, "geometry"] = gdf.loc[invalid, "geometry"].make_valid()

    adm1 = adm1[["shapeID", "shapeName", "geometry"]].rename(
        columns={"shapeID": "state_shape_id", "shapeName": "boundary_state"}
    )
    adm1["boundary_state_key"] = adm1["boundary_state"].map(normalise_name)
    return adm1, assign_states(adm1, adm2)


def assign_states(adm1: gpd.GeoDataFrame, adm2: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Give each district polygon the state containing its representative point.

    representative_point() always lies inside the polygon, unlike the centroid of
    a crescent-shaped district. A point that falls in no state (a gap between the
    two files) takes the state with the largest overlap.
    """
    districts = adm2[["shapeID", "shapeName", "geometry"]].rename(columns={"shapeID": "shape_id", "shapeName": "shape_name"})
    districts["shape_name"] = districts["shape_name"].str.strip()
    points = districts.set_geometry(districts.representative_point())
    joined = gpd.sjoin(points, adm1[["boundary_state", "boundary_state_key", "geometry"]], how="left", predicate="within")
    joined = joined[~joined.index.duplicated(keep="first")]
    districts = districts.join(joined[["boundary_state", "boundary_state_key"]])

    missing = districts["boundary_state"].isna()
    if missing.any():
        overlap = gpd.overlay(districts.loc[missing, ["shape_id", "geometry"]], adm1, how="intersection")
        overlap["a"] = overlap.to_crs(config.EQUAL_AREA_CRS).area
        best = overlap.sort_values("a").drop_duplicates("shape_id", keep="last").set_index("shape_id")
        for col in ("boundary_state", "boundary_state_key"):
            districts.loc[missing, col] = districts.loc[missing, "shape_id"].map(best[col])
        log.info("Assigned %d district polygons to a state by largest overlap", int(missing.sum()))
    if districts["boundary_state"].isna().any():
        raise ValueError("Some district polygons could not be assigned to any state")

    districts["shape_key"] = districts["shape_name"].map(normalise_name)
    return districts


# --------------------------------------------------------------------------- matching


@dataclass(frozen=True)
class MatchResult:
    matches: pd.DataFrame    # district_id, shape_id, match_method, match_score
    unmatched: pd.DataFrame  # district_id, reason, best_candidate, best_score


def match_districts(
    crop: pd.DataFrame,
    polygons: pd.DataFrame,
    state_aliases: dict[str, str],
    district_aliases: dict[tuple[str, str], list[Alias]],
    threshold: int = FUZZY_THRESHOLD,
) -> MatchResult:
    """Match crop districts to polygons. Pure pandas (no geometry), so it is easy to test.

    crop:     district_id, state_key, district_key
    polygons: shape_id, shape_key, boundary_state_key
    """
    crop = crop.assign(boundary_state_key=crop["state_key"].map(lambda k: state_aliases.get(k, k)))
    boundary_states = set(polygons["boundary_state_key"])
    lookup = polygons.groupby(["boundary_state_key", "shape_key"])["shape_id"].apply(list).to_dict()

    matches: list[dict] = []
    unmatched: list[dict] = []
    claimed: dict[str, tuple[int, str]] = {}  # shape_id -> (district_id, method)
    done: set[int] = set()

    def claim(district_id: int, shape_ids: list[str], method: str, score: float = 100.0) -> None:
        for shape_id in shape_ids:
            if shape_id in claimed:  # callers check first; this guards the UNIQUE constraint
                raise ValueError(f"Polygon {shape_id} would be matched to districts {claimed[shape_id][0]} and {district_id}")
            matches.append({"district_id": district_id, "shape_id": shape_id, "match_method": method, "match_score": score})
            claimed[shape_id] = (district_id, method)
        done.add(district_id)

    def fail(district_id: int, reason: str, candidate: str | None = None, score: float | None = None) -> None:
        unmatched.append({"district_id": district_id, "reason": reason, "best_candidate": candidate, "best_score": score})
        done.add(district_id)

    # a. Reviewed aliases first, across all states.
    for row in crop.itertuples(index=False):
        aliases = district_aliases.get((row.state_key, row.district_key))
        if not aliases:
            continue
        targets = []
        for a in aliases:
            ids = lookup.get((a.boundary_state_key or row.boundary_state_key, a.boundary_key))
            if not ids or len(ids) > 1:
                raise ValueError(f"district_alias.csv: {a.boundary_key!r} does not identify one polygon "
                                 f"in {a.boundary_state_key or row.boundary_state_key}")
            if ids[0] in claimed:
                raise ValueError(f"district_alias.csv: {a.boundary_key!r} is aliased to two districts "
                                 f"({claimed[ids[0]][0]} and {row.district_id})")
            targets += ids
        claim(row.district_id, targets, "alias_split" if len(targets) > 1 else "alias")

    # b-d. Automatic matching within each state.
    for state_key, group in crop[~crop["district_id"].isin(done)].groupby("boundary_state_key", sort=True):
        if state_key not in boundary_states:
            for d in group["district_id"]:
                fail(d, "state_not_matched")
            continue

        polys = polygons[polygons["boundary_state_key"] == state_key]
        by_key = polys.groupby("shape_key")["shape_id"].apply(list).to_dict()
        by_compact = polys.assign(c=polys["shape_key"].map(compact_key)).groupby("c")["shape_id"].apply(list).to_dict()

        pending = []
        for row in group.itertuples(index=False):
            if row.district_key in by_key:
                found, method = by_key[row.district_key], "exact"
            elif compact_key(row.district_key) in by_compact:
                found, method = by_compact[compact_key(row.district_key)], "normalised"
            else:
                pending.append(row)
                continue
            if len(found) == 1 and found[0] in claimed and claimed[found[0]][1].startswith("alias"):
                # An alias has taken the polygon this district matches by name: the alias is almost
                # certainly wrong, and silently dropping this district would hide it.
                raise ValueError(f"district_alias.csv: the alias for district {claimed[found[0]][0]} takes "
                                 f"polygon {row.district_key!r}, which district {row.district_id} matches by name")
            if len(found) > 1 or found[0] in claimed:
                fail(row.district_id, "ambiguous_multiple_candidates" if len(found) > 1 else "candidate_already_claimed",
                     row.district_key, 100.0)
            else:
                claim(row.district_id, found, method)

        all_names = {fuzzy_key(k): k for k in polys["shape_key"]}
        free = polys[~polys["shape_id"].isin(claimed)]
        # Several free polygons can share a fuzzy key (same name twice in a state): keep all of them.
        free_names: dict[str, list[tuple[str, str]]] = {}
        for k, sid in zip(free["shape_key"], free["shape_id"]):
            free_names.setdefault(fuzzy_key(k), []).append((sid, k))
        proposals = []
        for row in pending:
            query = fuzzy_key(row.district_key)
            best_any = process.extractOne(query, list(all_names), scorer=fuzz.token_sort_ratio)
            ranked = process.extract(query, list(free_names), scorer=fuzz.token_sort_ratio, limit=2)
            if not ranked or ranked[0][1] < threshold:
                reason = "candidate_already_claimed" if best_any and best_any[1] >= threshold else "below_fuzzy_threshold"
                fail(row.district_id, reason, all_names[best_any[0]] if best_any else None,
                     round(best_any[1], 1) if best_any else None)
            elif len(free_names[ranked[0][0]]) > 1 or (
                len(ranked) > 1 and ranked[0][1] - ranked[1][1] < AMBIGUITY_MARGIN
            ):
                fail(row.district_id, "ambiguous_multiple_candidates", free_names[ranked[0][0]][0][1],
                     round(ranked[0][1], 1))
            else:
                shape_id, name = free_names[ranked[0][0]][0]
                proposals.append((row.district_id, shape_id, round(ranked[0][1], 1), name))

        # Two districts proposing the same polygon: the higher score wins.
        for district_id, shape_id, score, name in sorted(proposals, key=lambda p: -p[2]):
            if shape_id in claimed:
                fail(district_id, "candidate_already_claimed", name, score)
            else:
                claim(district_id, [shape_id], "fuzzy", score)

    match_cols = ["district_id", "shape_id", "match_method", "match_score"]
    unmatched_cols = ["district_id", "reason", "best_candidate", "best_score"]
    return MatchResult(
        pd.DataFrame(matches, columns=match_cols).sort_values(["district_id", "shape_id"], ignore_index=True),
        pd.DataFrame(unmatched, columns=unmatched_cols).sort_values("district_id", ignore_index=True),
    )


# --------------------------------------------------------------------------- pipeline step


CROP_DISTRICTS_SQL = """
SELECT d.district_id, s.state_key, s.state_name, d.district_key, d.district_name, d.first_year, d.last_year
FROM mart.dim_district AS d
JOIN mart.dim_state AS s USING (state_id)
ORDER BY d.district_id
"""


def failure_log(automatic: MatchResult, final: MatchResult, aliases: dict, crop: pd.DataFrame) -> pd.DataFrame:
    """Every district the automatic matcher could not place, with why and how it was (or was not) resolved.

    The reason is the reviewer's diagnosis from the alias seed when one exists,
    otherwise the matcher's own reason.
    """
    keys = crop.set_index("district_id")[["state_key", "district_key"]]
    resolved = final.matches.groupby("district_id")["match_method"].first()
    rows = []
    # Districts unmatched only in the final pass (possible if aliases change what is free) must not vanish.
    extra = final.unmatched[~final.unmatched["district_id"].isin(automatic.unmatched["district_id"])]
    for r in pd.concat([automatic.unmatched, extra], ignore_index=True).itertuples(index=False):
        state_key, district_key = keys.loc[r.district_id]
        alias = aliases.get((state_key, district_key))
        rows.append({
            "district_id": r.district_id,
            "reason": alias[0].reason if alias else r.reason,
            "matcher_reason": r.reason,
            "best_candidate": r.best_candidate,
            "best_score": r.best_score,
            "resolved_by": resolved.get(r.district_id),
        })
    return pd.DataFrame(rows, columns=["district_id", "reason", "matcher_reason", "best_candidate", "best_score", "resolved_by"])


def write_match_tables(con: duckdb.DuckDBPyConnection, polygons: pd.DataFrame, final: MatchResult, failures: pd.DataFrame) -> None:
    con.begin()
    try:
        for t in ("district_geo_failure", "district_geo_match", "boundary_district"):
            con.execute(f"DROP TABLE IF EXISTS mart.{t}")
        con.execute(
            """
            CREATE TABLE mart.boundary_district (
                shape_id        VARCHAR PRIMARY KEY,   -- geoBoundaries shapeID
                shape_name      VARCHAR NOT NULL,
                boundary_state  VARCHAR NOT NULL,      -- assigned spatially, see geo.assign_states
                land_area_ha    DOUBLE                 -- equal-area projection, filled by the area step
            )
            """
        )
        con.execute(
            """
            CREATE TABLE mart.district_geo_match (
                district_id   INTEGER NOT NULL REFERENCES mart.dim_district (district_id),
                shape_id      VARCHAR NOT NULL UNIQUE REFERENCES mart.boundary_district (shape_id),
                match_method  VARCHAR NOT NULL CHECK (match_method IN ('exact', 'normalised', 'fuzzy', 'alias', 'alias_split')),
                match_score   DOUBLE  NOT NULL,
                PRIMARY KEY (district_id, shape_id)
            )
            """
        )
        con.execute(
            """
            CREATE TABLE mart.district_geo_failure (
                district_id     INTEGER PRIMARY KEY REFERENCES mart.dim_district (district_id),
                reason          VARCHAR NOT NULL,
                matcher_reason  VARCHAR NOT NULL,
                best_candidate  VARCHAR,
                best_score      DOUBLE,
                resolved_by     VARCHAR   -- match method of the final match, NULL if still unmatched
            )
            """
        )
        con.register("_b", polygons[["shape_id", "shape_name", "boundary_state"]])
        con.execute("INSERT INTO mart.boundary_district SELECT shape_id, shape_name, boundary_state, NULL FROM _b")
        con.register("_m", final.matches)
        con.execute("INSERT INTO mart.district_geo_match SELECT district_id, shape_id, match_method, match_score FROM _m")
        con.register("_f", failures)
        con.execute(
            "INSERT INTO mart.district_geo_failure SELECT district_id, reason, matcher_reason, best_candidate, "
            "CAST(best_score AS DOUBLE), resolved_by FROM _f"
        )
        for v in ("_b", "_m", "_f"):
            con.unregister(v)
        con.commit()
    except Exception:
        con.rollback()
        raise


def write_unmatched_csv(con: duckdb.DuckDBPyConnection, path: Path | None = None) -> Path:
    path = path or config.REPORTS_DIR / "unmatched_districts.csv"
    df = con.execute(
        """
        SELECT s.state_name AS state, d.district_name AS district, d.first_year, d.last_year,
               (SELECT count(*) FROM mart.fact_crop_production AS f WHERE f.district_id = d.district_id) AS fact_rows,
               u.reason, u.matcher_reason, u.best_candidate, u.best_score,
               CASE WHEN u.resolved_by IS NULL THEN 'unmatched' ELSE 'resolved' END AS status,
               (SELECT string_agg(b.shape_name, '; ' ORDER BY b.shape_name)
                  FROM mart.district_geo_match AS m JOIN mart.boundary_district AS b USING (shape_id)
                 WHERE m.district_id = d.district_id) AS matched_polygons
        FROM mart.district_geo_failure AS u
        JOIN mart.dim_district AS d USING (district_id)
        JOIN mart.dim_state AS s USING (state_id)
        ORDER BY status DESC, u.reason, state, district
        """
    ).df()
    df["suggested_resolution"] = df["reason"].map(RESOLUTIONS)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def match_step(con: duckdb.DuckDBPyConnection, adm2: gpd.GeoDataFrame) -> tuple[MatchResult, MatchResult]:
    crop = con.execute(CROP_DISTRICTS_SQL).df()
    state_aliases, district_aliases = load_state_aliases(), load_district_aliases()
    known = set(zip(crop["state_key"], crop["district_key"]))
    for state_key, district_key in sorted(set(district_aliases) - known):
        log.warning("district_alias.csv: no crop district %s / %s; check the spelling (row ignored)",
                    state_key, district_key)
    automatic = match_districts(crop, adm2, state_aliases, {})
    final = match_districts(crop, adm2, state_aliases, district_aliases)
    failures = failure_log(automatic, final, district_aliases, crop)
    write_match_tables(con, adm2, final, failures)
    path = write_unmatched_csv(con)

    n = len(crop)
    auto_n, final_n = automatic.matches["district_id"].nunique(), final.matches["district_id"].nunique()
    log.info("Automatic match: %d of %d districts (%.1f%%); with reviewed aliases: %d (%.1f%%). Failures -> %s",
             auto_n, n, 100 * auto_n / n, final_n, 100 * final_n / n, path)
    return automatic, final
