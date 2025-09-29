import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dev.db")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MAX_QUERY_ROWS = int(os.getenv("MAX_QUERY_ROWS", "10000"))

# Allowed table prefix for tables created by this service
ALLOWED_TABLE_PREFIX = "tbl_"
