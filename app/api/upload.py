from fastapi import APIRouter, File, UploadFile, HTTPException
from app.services.excel_service import process_excel_upload
from app.db.models import init_db
from app.db.engine import engine
from app.db import models as dbmodels
import asyncio

router = APIRouter()

# initialize metadata table
init_db()

@router.post("/upload")
async def upload_excel(file: UploadFile = File(...), sheet: str = None):
    # basic check
    if not (file.filename.endswith(".xls") or file.filename.endswith(".xlsx")):
        raise HTTPException(status_code=400, detail="Only .xls or .xlsx files are accepted")
    try:
        result = await process_excel_upload(file)
        # Optionally persist metadata - omitted for brevity
        return {"status": "ok", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
