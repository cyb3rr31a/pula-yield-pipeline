from __future__ import annotations

import pytest

from pula.names import normalise_name, tidy_text

CASES = [
    ("Kharif     ", "KHARIF"),
    ("Whole Year ", "WHOLE YEAR"),
    ("Jammu and Kashmir ", "JAMMU AND KASHMIR"),
    ("Rapeseed &Mustard", "RAPESEED AND MUSTARD"),
    ("Other  Rabi pulses", "OTHER RABI PULSES"),
    ("Moong(Green Gram)", "MOONG GREEN GRAM"),
    ("other misc. pulses", "OTHER MISC PULSES"),
    ("Horse-gram", "HORSE GRAM"),
    ("SPSR NELLORE", "SPSR NELLORE"),
    ("24 PARAGANAS NORTH", "24 PARAGANAS NORTH"),
    ("Ñuble", "NUBLE"),
    ("   ", None),
    ("", None),
    (None, None),
]


@pytest.mark.parametrize("raw, expected", CASES)
def test_normalise_name(raw, expected):
    assert normalise_name(raw) == expected


NON_ASCII = ["Kanchipuram\u2013East", "Stra\u00dfe", "\uff21\uff22\uff23", "Caf\u00e9 Noir", "a\u00a0b", "\u014cita", "Ny\u00e4ng"]


def test_non_ascii_punctuation_separates_words():
    assert normalise_name("Kanchipuram\u2013East") == "KANCHIPURAM EAST"


def test_python_and_sql_normalisers_agree(con):
    for raw in [r for r, _ in CASES] + NON_ASCII:
        sql_value = con.execute("SELECT pula_norm(?)", [raw]).fetchone()[0]
        assert sql_value == normalise_name(raw), raw


@pytest.mark.parametrize(
    "raw, expected",
    [("Kharif     ", "Kharif"), ("Other  Rabi pulses", "Other Rabi pulses"), (" a\tb ", "a b"), ("  ", None), (None, None)],
)
def test_tidy_text_matches_sql(con, raw, expected):
    assert tidy_text(raw) == expected
    assert con.execute("SELECT pula_tidy(?)", [raw]).fetchone()[0] == expected
