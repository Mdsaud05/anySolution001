import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "app" / "templates"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/anysolution.db")

# Security & Sessions
SECRET_KEY = os.getenv("SECRET_KEY", "anysolution-super-secret-key-2026-secure-jwt-session")
SESSION_COOKIE_NAME = "anysolution_session"
SESSION_MAX_AGE = 86400 * 7  # 7 days

# Site Info
SITE_NAME = "AnySolution"
SITE_EMAIL = "contact@anysolution.com"
SITE_PHONE = "+91 98765 43210"
DEFAULT_CURRENCY = "INR"
