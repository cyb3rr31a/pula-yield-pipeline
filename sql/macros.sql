-- Text helpers used across layers. Registered as TEMP macros on every connection
-- (src/pula/db.py) so they never get stale in the database file.
-- Python mirrors: src/pula/names.py (tests/test_names.py checks they agree).

-- Display form: trim, collapse internal whitespace, keep case. Empty -> NULL.
CREATE OR REPLACE TEMP MACRO pula_tidy(s) AS
    nullif(trim(regexp_replace(s, '\s+', ' ', 'g')), '');

-- Strict parsing. TRY_CAST alone is too forgiving for partner data: it rounds
-- '2010.5' to the integer 2011, reads '0x10' as 16 and accepts 'NaN' and 'inf'.
-- These macros return NULL unless the text is a plain number, so the clean
-- layer's *_unparsed flags catch everything else.
CREATE OR REPLACE TEMP MACRO pula_to_year(s) AS
    CASE WHEN regexp_full_match(pula_tidy(s), '[0-9]{4}') THEN CAST(pula_tidy(s) AS INTEGER) END;

CREATE OR REPLACE TEMP MACRO pula_to_number(s) AS
    CASE WHEN regexp_full_match(pula_tidy(s), '[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?')
          AND isfinite(TRY_CAST(pula_tidy(s) AS DOUBLE))   -- '1e400' overflows to infinity
         THEN TRY_CAST(pula_tidy(s) AS DOUBLE) END;

-- Join key: '&' -> AND, strip accents, upper-case, non-alphanumeric runs -> one space, trim.
CREATE OR REPLACE TEMP MACRO pula_norm(s) AS
    nullif(
        trim(regexp_replace(upper(strip_accents(replace(s, '&', ' and '))), '[^A-Z0-9]+', ' ', 'g')),
        ''
    );
