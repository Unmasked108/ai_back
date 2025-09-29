from sqlalchemy import create_engine, text
from app.config import DATABASE_URL

# Create SQLAlchemy engine
# For sqlite: check "check_same_thread" parameter for SQLAlchemy/pandas interactions
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})

def get_engine():
    return engine

def execute_read_query(sql: str, params: dict = None, limit: int = None):
    """
    Execute a read-only SQL and return rows as list[dict] and column info.
    """
    with engine.connect() as conn:
        if limit is not None and "limit" not in sql.lower():
            sql = f"{sql.rstrip().rstrip(';')} LIMIT {limit}"
        res = conn.execute(text(sql), params or {})
        rows = [dict(row._mapping) for row in res.fetchall()]
        columns = res.keys()
    return rows, list(columns)
