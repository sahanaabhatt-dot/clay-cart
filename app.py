import os
from flask import Flask, session, url_for
from config import Config
from database.db import init_database, get_db_engine
from models.store_model import StoreModel
from routes import customer_bp, admin_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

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
