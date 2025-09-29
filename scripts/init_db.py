"""
Script to initialize database metadata (optional).
"""
from app.db.models import init_db

if __name__ == "__main__":
    init_db()
    print("DB metadata initialized.")
