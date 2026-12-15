-- Text helpers used across layers. Registered as TEMP macros on every connection
-- (src/pula/db.py) so they never get stale in the database file.
-- Python mirrors: src/pula/names.py (tests/test_names.py checks they agree).

-- Display form: trim, collapse internal whitespace, keep case. Empty -> NULL.
CREATE OR REPLACE TEMP MACRO pula_tidy(s) AS
    nullif(trim(regexp_replace(s, '\s+', ' ', 'g')), '');

-- Join key: '&' -> AND, strip accents, upper-case, non-alphanumeric runs -> one space, trim.
CREATE OR REPLACE TEMP MACRO pula_norm(s) AS
    nullif(
        trim(regexp_replace(upper(strip_accents(replace(s, '&', ' and '))), '[^A-Z0-9]+', ' ', 'g')),
        ''
    );
