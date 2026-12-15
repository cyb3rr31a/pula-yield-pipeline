"""Name normalisation shared by the clean layer (SQL) and geo matching (Python).

The SQL macro `pula_norm` in sql/macros.sql implements the same rules;
tests/test_names.py checks the two agree.

Rules, in order:
  1. '&' becomes ' and '                    ("Rapeseed &Mustard" -> "Rapeseed  and Mustard")
  2. accents are stripped                   ("Ñ" -> "N")
  3. upper-case
  4. every run of non-alphanumerics -> ' '  (punctuation, brackets, repeated spaces)
  5. trim; empty -> None
"""

from __future__ import annotations

import re
import unicodedata

_NON_ALNUM = re.compile(r"[^A-Z0-9]+")


def normalise_name(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.replace("&", " and ")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = _NON_ALNUM.sub(" ", text.upper()).strip()
    return text or None


def tidy_text(value: str | None) -> str | None:
    """Display form: trimmed, internal whitespace collapsed, case kept. Mirrors `pula_tidy`."""
    if value is None:
        return None
    text = re.sub(r"\s+", " ", value).strip()
    return text or None
