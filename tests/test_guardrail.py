import pytest
from src.guardrail import SQLGuardrailError, validate_and_sanitize_sql


def test_allows_select_and_injects_limit():
    out = validate_and_sanitize_sql("SELECT category, price FROM products")
    assert "LIMIT 100" in out.upper()


def test_preserves_smaller_limit():
    out = validate_and_sanitize_sql("SELECT category, price FROM products LIMIT 5")
    assert "LIMIT 5" in out.upper()


def test_clamps_excessive_limit():
    out = validate_and_sanitize_sql("SELECT category, price FROM products LIMIT 5000")
    assert "LIMIT 100" in out.upper()


def test_blocks_empty_query():
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql("   ")


def test_blocks_drop_statement():
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql("DROP TABLE orders")


def test_blocks_insert_statement():
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql("INSERT INTO orders (id) VALUES (1)")


def test_blocks_multi_statement_injection():
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql("SELECT * FROM orders; DELETE FROM orders;")


def test_blocks_into_outfile():
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql("SELECT * FROM orders INTO OUTFILE '/tmp/dump.csv'")


def test_blocks_pii_column():
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql("SELECT customer_id, email FROM customers")


def test_blocks_pii_column_in_subquery():
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql("SELECT id FROM (SELECT id, password_hash FROM users) t")
