#!/usr/bin/env python3
"""Ensure admin permission columns exist in the admins table (dev helper)."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app.database import engine
from sqlalchemy import text

sqls = [
    "ALTER TABLE admins ADD COLUMN IF NOT EXISTS can_suspend BOOLEAN DEFAULT TRUE;",
    "ALTER TABLE admins ADD COLUMN IF NOT EXISTS can_approve_benefits BOOLEAN DEFAULT TRUE;",
    "ALTER TABLE admins ADD COLUMN IF NOT EXISTS can_override_decisions BOOLEAN DEFAULT FALSE;",
    "ALTER TABLE sessions ADD COLUMN IF NOT EXISTS citizen_state_at_login VARCHAR;",
    "ALTER TABLE benefits ADD COLUMN IF NOT EXISTS eligibility_snapshot JSONB;",
    "ALTER TABLE benefits ADD COLUMN IF NOT EXISTS risk_score INTEGER DEFAULT 0;",
    "ALTER TABLE benefits ADD COLUMN IF NOT EXISTS risk_factors JSONB;",
    "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS reason VARCHAR;",
]

with engine.connect() as conn:
    for s in sqls:
        try:
            conn.execute(text(s))
            print('Executed:', s)
        except Exception as e:
            print('Error executing:', s, e)
    conn.commit()

print('Done')
