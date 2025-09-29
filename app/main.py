import sys
import os
sys.path.append(os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import upload, query
import logging

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="AI Data Agent - Backend")

# CORS: allow your frontend origin (update in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # make specific in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api")
app.include_router(query.router, prefix="/api")
