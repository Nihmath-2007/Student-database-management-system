"""
Idempotent database migration helper for PostgreSQL (Render) and SQLite (local).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.seed_data import init_db


def run_migration():
    print("Starting Render/SQLite database migration...")
    init_db()
    print("Migration finished successfully.")


if __name__ == '__main__':
    run_migration()
