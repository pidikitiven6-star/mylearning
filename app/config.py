# app/config.py
import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
	# Fall back to a local file-based SQLite DB for development when
	# PostgreSQL is not available. This makes the app runnable out-of-the-box
	# in developer environments (WSL, laptops) without a DB server.
	DATABASE_URL = "sqlite:///./gov_app1_dev.db"

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret")
