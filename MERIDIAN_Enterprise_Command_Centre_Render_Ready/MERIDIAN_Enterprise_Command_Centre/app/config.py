import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("MERIDIAN_DB_PATH", str(BASE_DIR / "database" / "meridian.db")))
UPLOAD_DIR = Path(os.environ.get("MERIDIAN_UPLOAD_DIR", str(BASE_DIR / "uploads")))
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
SESSION_HOURS = int(os.environ.get("MERIDIAN_SESSION_HOURS", "8"))
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
COOKIE_SECURE = os.environ.get("MERIDIAN_COOKIE_SECURE", "").lower() in ("1", "true", "yes")
