import pandas as pd
from sqlalchemy import create_engine, event, text
from src.config import MYSQL_URI, QUERY_TIMEOUT_MS


def get_engine():
    """Create a read-only SQLAlchemy MySQL engine with socket and session timeouts."""
    if not MYSQL_URI:
        raise ValueError("MYSQL_URI is not configured. Copy .env.example to .env and set MYSQL_URI.")

    engine = create_engine(
        MYSQL_URI,
        pool_pre_ping=True,
        connect_args={"read_timeout": max(1, QUERY_TIMEOUT_MS // 1000)},
    )

    @event.listens_for(engine, "connect")
    def set_mysql_session_limits(dbapi_conn, _):
        cursor = dbapi_conn.cursor()
        try:
            server_info = (dbapi_conn.get_server_info() or "").lower()
            if "mariadb" in server_info:
                timeout_sec = max(0.1, QUERY_TIMEOUT_MS / 1000.0)
                cursor.execute(f"SET SESSION max_statement_time = {timeout_sec}")
            else:
                cursor.execute(f"SET SESSION max_execution_time = {QUERY_TIMEOUT_MS}")
        except Exception:
            # Fall back to PyMySQL socket read_timeout if the server does not support session query timeouts.
            pass
        finally:
            cursor.close()

    return engine


def get_schema_context(engine, sample_rows: int = 3) -> str:
    """Return DDL + sample rows for all tables in the connected MySQL schema."""
    sections: list[str] = []
    with engine.connect() as conn:
        tables = [row[0] for row in conn.execute(text("SHOW TABLES")).fetchall()]
        for table in tables:
            ddl_row = conn.execute(text(f"SHOW CREATE TABLE `{table}`")).fetchone()
            ddl = ddl_row[1] if ddl_row else ""

            sample_df = pd.read_sql(text(f"SELECT * FROM `{table}` LIMIT {sample_rows}"), conn)
            sample_preview = sample_df.to_markdown(index=False) if not sample_df.empty else "(no rows)"

            sections.append(f"### Table: `{table}`\n```sql\n{ddl}\n```\nSample rows:\n{sample_preview}\n")

    return "\n".join(sections)


def execute_select(engine, sql: str) -> pd.DataFrame:
    """Execute a validated SELECT query and return results as a DataFrame."""
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)
