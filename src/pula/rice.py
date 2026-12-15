"""Part C output: district layer with average rice yield 2010-2014, plus a static map.

One feature per 2021 district polygon. A polygon gets the yield of the crop
district matched to it; polygons of a district split after 2015 (Warangal,
Karbi Anglong) all carry the parent's value, and polygons with no crop district
have no value. `data_status` says which case applies.
"""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb
import geopandas as gpd
import matplotlib
import pandas as pd

matplotlib.use("Agg")  # no display needed; the map is written to a file
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from pula import config  # noqa: E402
from pula.markdown import md_table  # noqa: E402

log = logging.getLogger(__name__)

START_YEAR, END_YEAR = 2010, 2014
LAYER = f"rice_yield_{START_YEAR}_{END_YEAR}"
MIN_YEARS = 3  # fewer years than this is shown, but marked low_coverage

_ATTRIBUTES_SQL = """
SELECT b.shape_id, b.shape_name, b.boundary_state, b.land_area_ha,
       m.district_id, d.district_name AS crop_district, s.state_name AS crop_state, m.match_method,
       r.rice_yield_t_ha, r.n_years, r.years, r.min_annual_yield_t_ha, r.max_annual_yield_t_ha,
       r.mean_rice_area_ha, r.years_with_outlier_flag,
       i.likely_cause AS area_check_issue,
       (SELECT count(*) FROM mart.district_geo_match m2 WHERE m2.district_id = m.district_id) AS polygons_for_district
FROM mart.boundary_district b
LEFT JOIN mart.district_geo_match m USING (shape_id)
LEFT JOIN mart.dim_district d USING (district_id)
LEFT JOIN mart.dim_state s USING (state_id)
LEFT JOIN mart.rice_yield_district r USING (district_id)
LEFT JOIN mart.district_area_issue i USING (district_id)
"""


def _status(row) -> str:
    if pd.isna(row["district_id"]):
        return "no_crop_district"
    if pd.isna(row["rice_yield_t_ha"]):
        return "no_rice_in_series"
    if row["polygons_for_district"] > 1:
        return "parent_value_on_successor"
    if row["n_years"] < MIN_YEARS:
        return "low_coverage"
    return "ok"


def build_layer(con: duckdb.DuckDBPyConnection, adm2: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    sql = (config.SQL_DIR / "geo" / "rice_yield.sql").read_text(encoding="utf-8")
    con.execute(sql.replace("{start}", str(START_YEAR)).replace("{end}", str(END_YEAR)))
    attrs = con.execute(_ATTRIBUTES_SQL).df()
    layer = adm2[["shape_id", "geometry"]].merge(attrs, on="shape_id", how="left", validate="one_to_one")
    layer["data_status"] = layer.apply(_status, axis=1)
    layer["district_id"] = layer["district_id"].astype("Int64")
    layer["n_years"] = layer["n_years"].astype("Int64")
    layer["years_with_outlier_flag"] = layer["years_with_outlier_flag"].astype("Int64")
    return gpd.GeoDataFrame(layer.drop(columns="polygons_for_district"), geometry="geometry", crs=adm2.crs)


def write_geopackage(layer: gpd.GeoDataFrame, adm1: gpd.GeoDataFrame, path: Path | None = None) -> Path:
    path = path or config.OUTPUTS_DIR / f"{LAYER}.gpkg"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()  # rewrite from scratch so reruns are identical
    layer.to_file(path, layer=LAYER, driver="GPKG")
    adm1[["boundary_state", "geometry"]].to_file(path, layer="states", driver="GPKG")
    return path


def write_map(layer: gpd.GeoDataFrame, adm1: gpd.GeoDataFrame, path: Path | None = None) -> Path:
    path = path or config.REPORTS_DIR / "rice_yield_map.png"
    path.parent.mkdir(parents=True, exist_ok=True)

    # Plot in the equal-area projection (shapes as on a normal map of India) with
    # geometry simplified to about 1 km for drawing only; the GeoPackage keeps full detail.
    districts = layer.to_crs(config.EQUAL_AREA_CRS)
    districts["geometry"] = districts.geometry.simplify(1000, preserve_topology=True)
    states = adm1.to_crs(config.EQUAL_AREA_CRS)
    states["geometry"] = states.geometry.simplify(1000, preserve_topology=True)

    has_value = districts["rice_yield_t_ha"].notna()
    values = districts.loc[has_value, "rice_yield_t_ha"]
    vmin, vmax = values.quantile(0.02), values.quantile(0.98)  # keep a few extremes from washing out the scale

    fig, ax = plt.subplots(figsize=(10, 11), dpi=150)
    districts[~has_value].plot(ax=ax, color="#d9d9d9", edgecolor="white", linewidth=0.2)
    districts[has_value].plot(
        ax=ax, column="rice_yield_t_ha", cmap="YlGn", vmin=vmin, vmax=vmax, edgecolor="white", linewidth=0.2,
        legend=True,
        legend_kwds={"label": f"Average rice yield {START_YEAR}-{END_YEAR} (t/ha)", "shrink": 0.6, "extend": "both"},
    )
    low = districts["data_status"] == "low_coverage"
    if low.any():
        districts[low].plot(ax=ax, facecolor="none", edgecolor="#555555", hatch="////", linewidth=0.3)
    states.boundary.plot(ax=ax, color="#333333", linewidth=0.5)

    counts = districts["data_status"].value_counts()
    handles = [Patch(facecolor="#d9d9d9", label=f"No rice data ({int((~has_value).sum())} district polygons)")]
    if low.any():
        handles.append(Patch(facecolor="white", edgecolor="#555555", hatch="////",
                             label=f"Fewer than {MIN_YEARS} years ({int(counts.get('low_coverage', 0))})"))
    ax.legend(handles=handles, loc="lower left", frameon=False, fontsize=8)
    ax.set_title(f"Average rice yield by district, {START_YEAR}-{END_YEAR}", fontsize=13, loc="left")
    ax.text(
        0, -0.04,
        "Yield = production / area in tonnes per hectare, area-weighted across seasons each year, then averaged over "
        "years.\nOnly rows that pass the data quality rules. Boundaries: geoBoundaries 2021; districts created after "
        "2015 have no data of their own.\nSource: Ministry of Agriculture via Kaggle 'Crop Production in India'.",
        transform=ax.transAxes, fontsize=7, va="top", color="#444444",
    )
    ax.set_axis_off()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


STATUS_MEANING = {
    "ok": "Matched district with rice yields in at least 3 of the 5 years.",
    "low_coverage": f"Rice yields in fewer than {MIN_YEARS} of the 5 years; shown hatched on the map.",
    "parent_value_on_successor": "District split after 2015; each successor polygon shows the parent's value.",
    "no_rice_in_series": "Matched district, but no 2010-2014 rice row passed the data quality rules.",
    "no_crop_district": "No crop-data district for this polygon (created after 2015, or outside the data).",
}


def report_section(layer: gpd.GeoDataFrame) -> list[str]:
    status = layer["data_status"].value_counts().rename_axis("data_status").reset_index(name="polygons")
    status["meaning"] = status["data_status"].map(STATUS_MEANING)
    # One value per crop district (successor polygons repeat their parent's value).
    per_district = layer.dropna(subset=["rice_yield_t_ha"]).drop_duplicates("district_id")
    y = per_district["rice_yield_t_ha"]
    covered = per_district[per_district["n_years"] >= MIN_YEARS]
    cols = ["crop_state", "crop_district", "rice_yield_t_ha", "n_years", "min_annual_yield_t_ha",
            "max_annual_yield_t_ha", "mean_rice_area_ha"]
    top = covered.nlargest(5, "rice_yield_t_ha")[cols]
    bottom = covered.nsmallest(5, "rice_yield_t_ha")[cols]
    by_state = (
        covered.groupby("crop_state")["rice_yield_t_ha"].agg(["count", "median"]).round(2)
        .query("count >= 3").sort_values("median", ascending=False)
        .rename(columns={"count": "districts", "median": "median_t_ha"}).reset_index()
    )
    flagged = int((per_district["years_with_outlier_flag"].fillna(0) > 0).sum())
    low = per_district[per_district["n_years"] < MIN_YEARS]
    low_states = low["crop_state"].value_counts()
    low_text = ", ".join(f"{s} ({n})" for s, n in low_states.head(6).items())
    return [
        f"## Rice yield {START_YEAR}-{END_YEAR} (Part C output)\n",
        f"`outputs/{LAYER}.gpkg` has one feature per 2021 district polygon (layer `{LAYER}`, EPSG:4326, full "
        "geometry) plus a `states` layer; `reports/rice_yield_map.png` maps it. For each crop district, each "
        "year's yield is total rice production / total rice area over that year's seasons (area-weighted), "
        "and the five annual yields are averaged. Only rows in the yield series are used, so no unit, zero, "
        "duplicate or implausible values reach the map.\n",
        md_table(status),
        f"\n{len(per_district)} crop districts have a value. Median {y.median():.2f} t/ha, range "
        f"{y.min():.2f} to {y.max():.2f} t/ha. {flagged} districts include at least one year flagged as a "
        "statistical outlier in its own series; those years are kept (they may be real bad years) and counted "
        "in `years_with_outlier_flag`.\n",
        f"\n{len(low)} districts have fewer than {MIN_YEARS} years of rice yield in the window. They are "
        f"concentrated in states with thin reporting in 2010-2014 ({low_text}); Rajasthan and Himachal Pradesh, "
        "for example, stop reporting after 2010. Their averages rest on one or two years and should not be used "
        "for pricing without more data.\n",
        f"\nHighest and lowest averages among districts with at least {MIN_YEARS} years:\n",
        md_table(top),
        "\n",
        md_table(bottom),
        f"\nThe lowest averages are all in {', '.join(sorted(bottom['crop_state'].unique()))}, where rice is a "
        "minor crop in these districts. Averages below 0.5 t/ha are well under any irrigated or rainfed norm and "
        "should be confirmed with the partner before pricing. State medians (states with at least 3 such "
        "districts):\n",
        md_table(by_state),
        "\nThe ordering is plausible: Tamil Nadu, Punjab and Andhra Pradesh, where rice is largely irrigated, "
        "come first, and the rainfed central and western states come last. This is a sense check, not a "
        "validation against official state yields.\n",
    ]


def rice_step(con: duckdb.DuckDBPyConnection, adm1: gpd.GeoDataFrame, adm2: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    layer = build_layer(con, adm2)
    gpkg = write_geopackage(layer, adm1)
    png = write_map(layer, adm1)
    log.info("Rice layer: %s; wrote %s and %s",
             layer["data_status"].value_counts().to_dict(), gpkg, png)
    return layer
