#!/usr/bin/env python3
"""
Simple admin seeding script for local/dev environments.
Usage (WSL):
    source venv/bin/activate
    python3 scripts/seed_admin.py --email admin@example.com --employee E123 --password secret

This creates an Admin record if none exists with the given email.
"""
import argparse
import os
import sys

# Ensure project root is on sys.path so `from app...` imports work when the
# script is executed directly from the `scripts/` folder or from other cwd.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app.database import SessionLocal, Base, engine
from app.models.admin import Admin
from app.services.auth import hash_password


def ensure_tables():
    Base.metadata.create_all(bind=engine)


def seed_admin(email, employee_id, password, department="IT", clearance=5):
    db = SessionLocal()
    try:
        existing = db.query(Admin).filter(Admin.email == email).first()
        if existing:
            print("Admin already exists:", existing.email)
            return

        a = Admin(
            employee_id=employee_id,
            department=department,
            email=email,
            password_hash=hash_password(password),
            clearance_level=clearance,
            active=True,
            can_suspend=True,
            can_approve_benefits=True,
            can_override_decisions=False,
        )
        db.add(a)
        db.commit()
        print("Created admin:", email)
    finally:
        db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--employee", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    ensure_tables()
    seed_admin(args.email, args.employee, args.password)
