import os
import json
from app.config import OPENAI_API_KEY
import logging

logger = logging.getLogger(__name__)

# If OPENAI_API_KEY present, we use OpenAI API. Otherwise, fallback to a simple generator.
USE_OPENAI = bool(OPENAI_API_KEY)

if USE_OPENAI:
    import openai
    openai.api_key = OPENAI_API_KEY

def build_schema_description(table_name: str, columns: list) -> str:
    """
    columns: list of dicts: {'name': 'col_a', 'dtype': 'int', 'original': 'Original Name'}
    """
    parts = [f"{c['name']}: {c.get('dtype','text')}" for c in columns]
    return f"Table {table_name} with columns: " + ", ".join(parts)

def generate_sql_and_answer(question: str, table_name: str, columns: list) -> dict:
    """
    Returns {'sql': ..., 'answer_text': ...}
    Uses an LLM when available; otherwise returns a simple heuristic SQL
    """
    schema_text = build_schema_description(table_name, columns)
    if USE_OPENAI:
        prompt = f"""
You are a helpful assistant that translates natural language analysis questions into a safe, single SELECT SQL statement and a short explanation.

Question: {question}

Context: {schema_text}

Rules:
- Only output JSON with keys 'sql' and 'answer_text'.
- SQL must be a single SELECT statement and must reference the table name exactly: {table_name}
- No destructive statements.
- Add LIMIT 10000 if the result might be large.
- Use column names exactly as provided above.
Return only JSON.
"""
        try:
            resp = openai.ChatCompletion.create(
                model="gpt-4o-mini",    # change to available model in your account
                messages=[{"role":"system","content":"You are a SQL generator."},
                          {"role":"user","content":prompt}],
                temperature=0.0,
                max_tokens=512
            )
            text = resp['choices'][0]['message']['content']
            # Try to parse JSON from output
            # Some LLMs may wrap with backticks or text; attempt extraction
            first_brace = text.find("{")
            last_brace = text.rfind("}")
            if first_brace != -1 and last_brace != -1:
                json_text = text[first_brace:last_brace+1]
                data = json.loads(json_text)
                return {"sql": data.get("sql",""), "answer_text": data.get("answer_text","")}
            else:
                # fallback
                return {"sql": "", "answer_text": text}
        except Exception as e:
            logger.exception("OpenAI call failed: %s", e)
            return {"sql": "", "answer_text": f"LLM generation failed: {str(e)}"}
    else:
        # VERY naive fallback: try to pick a numeric column and aggregate
        numeric_cols = [c['name'] for c in columns if 'int' in c.get('dtype','').lower() or 'float' in c.get('dtype','').lower() or 'double' in c.get('dtype','').lower()]
        if numeric_cols:
            num = numeric_cols[0]
            # try to pick a categorical column for group by
            cat_cols = [c['name'] for c in columns if c['name'] not in numeric_cols]
            if cat_cols:
                cat = cat_cols[0]
                sql = f"SELECT {cat}, SUM({num}) AS sum_{num} FROM {table_name} GROUP BY {cat} ORDER BY sum_{num} DESC LIMIT 100;"
                answer = f"Aggregated {num} by {cat} (fallback heuristic)."
            else:
                sql = f"SELECT SUM({num}) AS total_{num} FROM {table_name} LIMIT 100;"
                answer = f"Summed {num} (fallback heuristic)."
        else:
            # no numeric column - return first 50 rows
            sql = f"SELECT * FROM {table_name} LIMIT 50;"
            answer = "Returned sample rows because no numeric columns were detected (fallback)."
        return {"sql": sql, "answer_text": answer}
