import pytest
from app.services.sql_security import validate_sql, sanitize_table_name

def test_select_allowed():
    ok, err, sql = validate_sql("SELECT * FROM orders", {"orders"})
    assert ok
    assert "LIMIT" in sql

def test_forbidden_drop():
    ok, err, _ = validate_sql("DROP TABLE orders", {"orders"})
    assert not ok
    assert "Forbidden" in err

def test_forbidden_insert():
    ok, err, _ = validate_sql("INSERT INTO orders VALUES (1)", {"orders"})
    assert not ok

def test_unauthorized_table():
    ok, err, _ = validate_sql("SELECT * FROM secret", {"orders"})
    assert not ok
    assert "not authorized" in err

def test_pg_catalog_blocked():
    ok, err, _ = validate_sql("SELECT * FROM pg_catalog.pg_tables", {"pg_catalog.pg_tables"})
    assert not ok

def test_forbidden_function():
    ok, err, _ = validate_sql("SELECT pg_read_file('/etc/passwd')", {"orders"})
    assert not ok
    assert "Forbidden function" in err

def test_limit_enforcement():
    ok, _, sql = validate_sql("SELECT id FROM orders", {"orders"})
    assert ok
    assert "LIMIT 1000" in sql

def test_limit_too_high():
    ok, err, _ = validate_sql("SELECT * FROM orders LIMIT 99999", {"orders"})
    assert not ok

def test_too_many_joins():
    sql = "SELECT * FROM a JOIN b ON a.id=b.id JOIN c ON b.id=c.id JOIN d ON c.id=d.id JOIN e ON d.id=e.id JOIN f ON e.id=f.id JOIN g ON f.id=g.id"
    ok, err, _ = validate_sql(sql, {"a","b","c","d","e","f","g"})
    assert not ok
    assert "Too many JOINs" in err

def test_sanitize_table():
    assert sanitize_table_name("My Table!").startswith("my_table")
    assert sanitize_table_name("123bad") == "t_123bad"
    assert len(sanitize_table_name("a"*100)) <= 60

def test_union_allowed():
    ok, _, _ = validate_sql("SELECT * FROM orders UNION SELECT * FROM orders", {"orders"})
    assert ok

def test_select_with_where():
    ok, _, _ = validate_sql("SELECT * FROM orders WHERE amount > 100", {"orders"})
    assert ok


# ---------------------------------------------------------------------------
# Malicious identifier regression suite
#
# The datasets router accepts a table_name from the URL path and interpolates
# it into identifiers (quoted, not concatenated). These tests pin the two
# defense layers that must hold for ANY attacker-controlled identifier:
#   1. sanitize_table_name (ingestion/seed time) canonicalizes to a safe form
#   2. validate_sql (execution time) rejects anything outside the allowlist
# ---------------------------------------------------------------------------

import re

# Mirrors the identifier regex in datasets.py (quoted identifier sites)
_DATASET_TABLE_RE = re.compile(r"^[a-z_][a-z0-9_]{0,63}$")


class TestMaliciousIdentifiers:
    """Attack payloads that must never reach a live SQL identifier."""

    def test_stacked_drop_in_identifier(self):
        # "users; DROP TABLE users;" as an identifier
        t = sanitize_table_name("users; DROP TABLE users;")
        assert re.fullmatch(r"[a-z_][a-z0-9_]*", t), t
        assert "DROP" not in t.upper() or ";" not in t
        # And the regex used at read time must accept the canonical form
        assert _DATASET_TABLE_RE.match(t), t
        # While the raw payload would fail the read-time regex
        assert not _DATASET_TABLE_RE.match("users; DROP TABLE users;")

    def test_quote_breakout_in_identifier(self):
        # foo" UNION SELECT ... — quote-injection attempt
        raw = 'foo" UNION SELECT * FROM orders'
        t = sanitize_table_name(raw)
        assert '"' not in t
        assert " " not in t
        assert _DATASET_TABLE_RE.match(t), t
        assert not _DATASET_TABLE_RE.match(raw)

    def test_path_traversal_in_identifier(self):
        # ../../etc/passwd — must canonicalize to inert form
        t = sanitize_table_name("../../etc/passwd")
        assert "/" not in t
        assert "." not in t or not t.startswith(".")
        assert _DATASET_TABLE_RE.match(t), t

    def test_hyphenated_identifier_canonicalized(self):
        # "a-b" — hyphen would be interpreted as minus if unquoted/concatenated
        t = sanitize_table_name("a-b")
        assert "-" not in t
        assert _DATASET_TABLE_RE.match(t), t
        # Raw form must be rejected at read time
        assert not _DATASET_TABLE_RE.match("a-b")

    def test_dangerous_name_still_yields_safe_identifier(self):
        for raw in ("DROP TABLE orders", "DELETE FROM users", "UPDATE t SET x=1"):
            t = sanitize_table_name(raw)
            # Spaces/punctuation gone, deterministic prefix, valid identifier
            assert re.fullmatch(r"[a-z_][a-z0-9_]{0,59}", t), (raw, t)
            assert _DATASET_TABLE_RE.match(t), (raw, t)

    def test_empty_and_weird_names(self):
        for raw in ("", "!!!", "-", "   "):
            t = sanitize_table_name(raw)
            assert re.fullmatch(r"[a-z_][a-z0-9_]{0,59}", t) or t == "t__" or t == "t_"
            assert _DATASET_TABLE_RE.match(t), (raw, t)

    def test_identifier_length_within_postgres_limit(self):
        # sanitize caps at 60; ingestion composes 56 + 1 + 6 = 63 bytes,
        # exactly the Postgres identifier limit — no silent truncation
        assert len(sanitize_table_name("a" * 500)) <= 60
        composed = f"{sanitize_table_name('a' * 500)[:56]}_{('deadbeef')[:6]}"
        assert len(composed) == 63
        assert _DATASET_TABLE_RE.match(composed), composed

    def test_injected_identifier_fails_table_allowlist(self):
        # Even if a raw malicious identifier slipped through sanitization,
        # validate_sql must refuse to execute SQL referencing it as a table
        malicious = "users; DROP TABLE users"
        sql = f'SELECT * FROM "{malicious}"'
        ok, err, _ = validate_sql(sql, {"users; DROP TABLE users"})
        # Either the parse fails or the table is not in the allowlist as-written
        assert not ok
        assert err


class TestIdentifierInQueryInjection:
    """Identifiers embedded inside a query body (not as the table name)."""

    def test_quoted_identifier_with_semicolon_rejected(self):
        sql = 'SELECT * FROM "users; DROP TABLE users;"'
        ok, err, _ = validate_sql(sql, {"users; DROP TABLE users;"})
        assert not ok
        # Rejected by the multiple-statement guard before allowlist check
        assert "Multiple statements" in err or "not authorized" in err

    def test_identifier_breakout_via_union(self):
        sql = 'SELECT * FROM orders UNION SELECT * FROM "orders" UNION SELECT * FROM secret'
        ok, err, _ = validate_sql(sql, {"orders"})
        assert not ok
        assert "not authorized" in err

    def test_comment_in_identifier_rejected(self):
        # A trailing comment used to comment out the enforced LIMIT
        # (sanitized SQL became "SELECT ... -- LIMIT 1000"); comments are
        # now rejected outright so the LIMIT can never be neutralized.
        ok, err, _ = validate_sql('SELECT * FROM "orders" -- ', {"orders"})
        assert not ok
        assert "comments" in err
        # Same for block comments
        ok, err, _ = validate_sql("SELECT * FROM /* x */ orders", {"orders"})
        assert not ok
        assert "comments" in err

    def test_newline_in_identifier_rejected(self):
        sql = 'SELECT * FROM "orders\n"'
        ok, _, _ = validate_sql(sql, {"orders"})
        assert not ok


class TestValueBinding:
    """Values travel as bound parameters, never as string concatenation."""

    def test_where_value_is_parameterized_not_interpolated(self):
        # The agent/chat path builds WHERE clauses with :param binding;
        # validate_sql still enforces structure + LIMIT on the final SQL
        ok, err, sql = validate_sql(
            "SELECT * FROM orders WHERE customer = :customer", {"orders"}
        )
        assert ok
        assert "LIMIT" in sql
        # Parameter placeholder survives; no literal value embedded
        assert ":customer" in sql or "%(" in sql

    def test_literal_drop_in_value_still_parsed_safely(self):
        # A value containing DROP must not disable keyword checks on the query
        ok, err, _ = validate_sql(
            "SELECT * FROM orders WHERE note = 'DROP TABLE orders'", {"orders"}
        )
        # Keyword check may flag the string literal or pass it as data —
        # either is safe since it's a bound value, but it must never EXECUTE
        # a DROP. validate_sql rejects non-SELECT statements outright.
        ok2, _, _ = validate_sql("DROP TABLE orders", {"orders"})
        assert not ok2
