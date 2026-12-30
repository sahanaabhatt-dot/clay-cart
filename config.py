import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or ("local-development-only-change-me" if os.environ.get("FLASK_ENV") != "production" else None)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8


    # Database backend: "mysql" (default for production/MCA demo) or "sqlite" (auto-fallback if MySQL is offline)
    DB_ENGINE = os.environ.get("DB_ENGINE", "mysql")

    # MySQL Configuration
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "clay_cart_db")

    # SQLite fallback path (used only if MySQL server is unreachable)
    # On Vercel serverless, only /tmp is writable.
    SQLITE_PATH = (
        "/tmp/clay_cart_fallback.db"
        if os.environ.get("VERCEL")
        else os.path.join(os.path.dirname(__file__), "database", "clay_cart_fallback.db")
    )

    # Configurable Payment Gateway Mode ('configurable_demo', 'razorpay', 'stripe', 'cod_only')
    PAYMENT_GATEWAY_MODE = os.environ.get("PAYMENT_GATEWAY_MODE", "configurable_demo")

    # Uploads
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "static", "images")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Cloudinary image storage
    CLOUDINARY_CLOUD_NAME = os.environ.get('CLOUDINARY_CLOUD_NAME', '').strip()
    CLOUDINARY_API_KEY = os.environ.get('CLOUDINARY_API_KEY', '').strip()
    CLOUDINARY_API_SECRET = os.environ.get('CLOUDINARY_API_SECRET', '').strip()
