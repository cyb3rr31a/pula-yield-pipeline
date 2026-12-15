from __future__ import annotations

from pula.ingest import load_raw_crop
from pula.profile import build_profile


def test_profile_runs_on_fixture_and_shows_padded_seasons(con, sample_csv):
    load_raw_crop(con, sample_csv)
    report = build_profile(con)

    assert report.startswith("# Raw data profile")
    for n in range(1, 15):
        assert f"## {n}. " in report
    # Raw season values are shown with their padding so trailing spaces are visible.
    assert "`Kharif     `" in report
    # Years are printed without a thousands separator.
    assert "| 2000 |" in report
