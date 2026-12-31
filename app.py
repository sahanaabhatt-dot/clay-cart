import os
import secrets
from flask import Flask, abort, request, session, url_for
from config import Config
from database.db import init_database, get_db_engine
from models.store_model import StoreModel
from routes import customer_bp, admin_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")
    app.config.setdefault("SESSION_COOKIE_SECURE", bool(os.environ.get("RENDER")))

    def get_csrf_token():
        token = session.get("_csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["_csrf_token"] = token
        return token

    app.jinja_env.globals["csrf_token"] = get_csrf_token

    @app.before_request
    def protect_state_changes():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        expected = session.get("_csrf_token")
        supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not expected or not supplied or not secrets.compare_digest(str(expected), str(supplied)):
            abort(400, description="Your form session expired. Refresh the page and try again.")
        return None

    @app.template_filter("media_url")
    def media_url(value):
        if not value:
            return ""
        value = str(value).strip()
        if value.startswith(("https://", "http://")):
            return value
        value = value.replace("\\", "/").lstrip("/")
        if value.startswith("images/"):
            value = value[len("images/"):]
        return url_for("static", filename="images/" + value)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Set a strong SECRET_KEY environment variable before production deployment.")

    # Initialize MySQL (or SQLite fallback if MySQL service is not running)
    init_database()

    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_global_context():
        customer = None
        if session.get("customer_id"):
            customer = StoreModel.get_customer_by_id(session["customer_id"])

        cart_token = session.get("cart_token")
        cart_count = StoreModel.get_cart_count(cart_token) if cart_token else 0

        return {
            "current_customer": customer,
            "cart_count": cart_count,
            "admin_username": session.get("admin_username", "Admin"),
            "active_db_engine": get_db_engine(),
        }

    @app.after_request
    def prevent_html_cache(response):
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="127.0.0.1", port=5000)
