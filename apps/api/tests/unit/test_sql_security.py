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
