from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from app.services.llm_service import generate_sql_and_answer
from app.services.query_service import execute_user_sql
from app.db.engine import engine
from app.config import ALLOWED_TABLE_PREFIX
import re

router = APIRouter()

class QueryPayload(BaseModel):
    table_id: str
    question: str

# In-memory allowed tables registry (simple). In production persist this.
_allowed_tables = set()

# Helper to refresh allowed tables from DB
def refresh_allowed_tables():
    with engine.connect() as conn:
        res = conn.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tbls = [r[0] for r in res.fetchall()]
        allowed = [t for t in tbls if t.startswith(ALLOWED_TABLE_PREFIX)]
        _allowed_tables.update(allowed)
refresh_allowed_tables()

@router.post("/query")
def query_route(payload: QueryPayload):
    table_id = payload.table_id
    question = payload.question
    if not table_id or not question:
        raise HTTPException(status_code=400, detail="table_id and question required")
    # update allowed tables
    refresh_allowed_tables()
    if table_id not in _allowed_tables:
        raise HTTPException(status_code=400, detail="Unknown or unauthorized table_id")

    # Get schema: query first row to infer columns and types
    # Use PRAGMA for sqlite or simple introspect via SELECT * LIMIT 1
    try:
        # derive columns
        rows, cols = execute_user_sql(f"SELECT * FROM {table_id} LIMIT 1", allowed_tables=list(_allowed_tables))
        # Build column metadata by querying a sample of data
        sample_rows, sample_cols = [], []
        with engine.connect() as conn:
            res = conn.execute(f"SELECT * FROM {table_id} LIMIT 20")
            sample_rows = [dict(r._mapping) for r in res.fetchall()]
            sample_cols = res.keys()
        # Build columns metadata
        columns_meta = []
        if sample_rows:
            first = sample_rows[0]
            for k in sample_cols:
                # infer dtype roughly
                val = first.get(k, None)
                dtype = type(val).__name__ if val is not None else "text"
                columns_meta.append({"name": k, "dtype": dtype, "original": k})
        else:
            # fallback: use column names from the table
            columns_meta = [{"name": c, "dtype": "text", "original": c} for c in sample_cols]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading table schema: {e}")

    # Generate SQL + answer_text using LLM
    llm_out = generate_sql_and_answer(question, table_id, columns_meta)
    sql = llm_out.get("sql", "").strip()
    answer_text = llm_out.get("answer_text", "")

    if not sql:
        raise HTTPException(status_code=500, detail=f"LLM did not produce SQL. {answer_text}")

    # Validate and execute SQL
    try:
        exec_result = execute_user_sql(sql, allowed_tables=list(_allowed_tables))
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "answer": answer_text,
        "sql": sql,
        "rows": exec_result["rows"],
        "columns": exec_result["columns"]
    }
