import sqlglot
from sqlglot import exp
from src.config import BLOCKED_COLUMNS, MAX_ROWS


class SQLGuardrailError(ValueError):
    """Raised when a generated SQL query violates safety policies."""


FORBIDDEN_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
    exp.Grant,
    exp.Into,
)


def validate_and_sanitize_sql(raw_sql: str, max_rows: int = MAX_ROWS) -> str:
    """Validate that raw_sql is a single safe SELECT query and enforce a row LIMIT."""
    if not raw_sql or not raw_sql.strip():
        raise SQLGuardrailError("Empty SQL query.")

    try:
        statements = sqlglot.parse(raw_sql, read="mysql")
    except sqlglot.errors.ParseError as exc:
        raise SQLGuardrailError(f"Invalid MySQL syntax: {exc}") from exc

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise SQLGuardrailError("Only a single SQL statement is permitted.")

    stmt = statements[0]
    if not isinstance(stmt, exp.Select):
        raise SQLGuardrailError(f"Only SELECT queries are allowed (got {type(stmt).__name__}).")

    for forbidden in FORBIDDEN_EXPRESSIONS:
        if stmt.find(forbidden) is not None:
            raise SQLGuardrailError(f"Forbidden SQL clause detected: {forbidden.__name__}.")

    for col in stmt.find_all(exp.Column):
        if col.name.lower() in BLOCKED_COLUMNS:
            raise SQLGuardrailError(f"Access to restricted column '{col.name}' is blocked.")

    existing_limit = stmt.args.get("limit")
    if existing_limit is None:
        stmt = stmt.limit(max_rows)
    elif isinstance(existing_limit.expression, exp.Literal) and existing_limit.expression.is_int:
        if int(existing_limit.expression.this) > max_rows:
            stmt = stmt.limit(max_rows)

    return stmt.sql(dialect="mysql")
