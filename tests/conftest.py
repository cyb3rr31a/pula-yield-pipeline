from __future__ import annotations

from pathlib import Path

import pytest

from pula import db

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def con(tmp_path):
    with db.connect(tmp_path / "test.duckdb") as connection:
        yield connection


@pytest.fixture
def sample_csv(tmp_path) -> Path:
    """A copy of the fixture CSV that a test may modify."""
    target = tmp_path / "crop_production.csv"
    target.write_bytes((FIXTURES / "crop_sample.csv").read_bytes())
    return target
