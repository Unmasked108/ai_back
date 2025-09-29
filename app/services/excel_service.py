import pandas as pd
import time, os
from fastapi import UploadFile
from app.utils.sanitize import sanitize_columns
from app.db.engine import get_engine
from sqlalchemy import text
from typing import Dict
import uuid
from app.config import ALLOWED_TABLE_PREFIX

TEMP_DIR = "/tmp/aiagent_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)

def _save_upload_to_disk(upload_file: UploadFile) -> str:
    tmp_name = f"{int(time.time())}_{upload_file.filename}"
    tmp_path = os.path.join(TEMP_DIR, tmp_name)
    content = upload_file.file.read()
    with open(tmp_path, "wb") as f:
        f.write(content)
    return tmp_path

async def process_excel_upload(upload_file: UploadFile, sheet: str = None) -> Dict:
    """
    Read Excel, sanitize columns, write to SQL table.
    Returns metadata including table_id and preview rows.
    """
    # Save to disk (UploadFile.file is SpooledTemporaryFile)
    tmp_path = _save_upload_to_disk(upload_file)

    xls = pd.ExcelFile(tmp_path)
    sheet_name = sheet or xls.sheet_names[0]
    df = pd.read_excel(xls, sheet_name=sheet_name)

    # sanitize
    col_map, df = sanitize_columns(df)

    # make a unique table name
    table_id = f"{ALLOWED_TABLE_PREFIX}{uuid.uuid4().hex[:12]}"
    table_name = table_id

    # write to SQL
    engine = get_engine()
    # to_sql via pandas (uses SQLAlchemy engine)
    df.to_sql(table_name, engine, index=False, if_exists="replace")

    preview_rows = df.head(20).to_dict(orient="records")
    columns = [{"name": c, "original": col_map.get(c, c), "dtype": str(df[c].dtype)} for c in df.columns]

    return {
        "table_id": table_id,
        "table_name": table_name,
        "columns": columns,
        "preview_rows": preview_rows,
        "sheet": sheet_name,
        "original_filename": upload_file.filename
    }
