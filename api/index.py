import os
import sys

# Ensure project root is on Python path for Vercel serverless execution
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

# Force SQLite on Vercel (no MySQL available)
os.environ.setdefault("DB_ENGINE", "sqlite")
os.environ.setdefault("FLASK_ENV", "production")

from app import app  # noqa: E402,F401
