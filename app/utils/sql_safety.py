import re
from app.config import ALLOWED_TABLE_PREFIX, MAX_QUERY_ROWS

DISALLOWED = [
    r"\bdelete\b", r"\bupdate\b", r"\binsert\b", r"\balter\b",
    r"\bdrop\b", r"\bcreate\b", r"\bgrant\b", r"\brevoke\b", r"\bexec\b",
    r"\btruncate\b"
]

SELECT_ONLY_RE = re.compile(r"^\s*select\s", re.I)

def is_safe_sql(sql: str, allowed_tables: list) -> (bool, str):
    lower = sql.lower()
    for pat in DISALLOWED:
        if re.search(pat, lower):
            return False, f"Disallowed SQL operation detected: {pat}"
    if not SELECT_ONLY_RE.search(sql):
        return False, "Only SELECT queries are allowed."
    # Check FROM uses allowed tables
    # A simple check: ensure every word starting with tbl_ is in allowed_tables
    tokens = re.findall(r"[a-zA-Z0-9_]+", sql)
    tbls_in_sql = set([t for t in tokens if t.startswith(ALLOWED_TABLE_PREFIX)])
    if not tbls_in_sql.issubset(set(allowed_tables)):
        return False, f"Query references tables not allowed: {tbls_in_sql - set(allowed_tables)}"
    # Enforce LIMIT — caller will add if missing
    return True, "ok"

def ensure_limit(sql: str, default: int = MAX_QUERY_ROWS) -> str:
    if "limit" in sql.lower():
        return sql
    return f"{sql.rstrip().rstrip(';')} LIMIT {default}"
