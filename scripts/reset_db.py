#!/usr/bin/env python3
"""Reset local DB: drop all and recreate tables. Use only in development."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app.database import engine, Base

if __name__ == '__main__':
    confirm = input("This will DROP and RECREATE ALL TABLES in the configured database. Continue? (yes/no): ")
    if confirm.lower() != 'yes':
        print("Aborted.")
        sys.exit(1)
    print("Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print("Creating all tables...")
    Base.metadata.create_all(bind=engine)
    print("Done.")
