from app.db.engine import execute_read_query
from app.utils.sql_safety import is_safe_sql, ensure_limit
from app.config import MAX_QUERY_ROWS
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

def execute_user_sql(sql: str, allowed_tables: List[str]) -> Dict:
    """
    Validate and execute the SQL, returning rows and columns.
    """
    safe, msg = is_safe_sql(sql, allowed_tables)
    if not safe:
        raise ValueError(f"Unsafe SQL: {msg}")

    sql_with_limit = ensure_limit(sql, default=MAX_QUERY_ROWS)
    rows, cols = execute_read_query(sql_with_limit, limit=MAX_QUERY_ROWS)
    return {"rows": rows, "columns": cols}
