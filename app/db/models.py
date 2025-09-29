# Simple metadata storage using SQLAlchemy if you later want to persist uploads.
from sqlalchemy import Table, Column, Integer, String, MetaData
from app.db.engine import engine

metadata = MetaData()

uploaded_tables = Table(
    "uploaded_tables",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("table_id", String, unique=True, nullable=False),
    Column("table_name", String, nullable=False),
    Column("original_filename", String),
    Column("sheet_name", String),
)

def init_db():
    metadata.create_all(engine)
