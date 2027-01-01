import os
import secrets
from flask import Flask, abort, jsonify, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException
from config import Config
from database.db import init_database, get_db_engine
from models.store_model import StoreModel
from routes import customer_bp, admin_bp
from services.payment_service import (
    ORDER_STATUS_LABELS,
    PAYMENT_METHOD_LABELS,
    PAYMENT_STATUS_LABELS,
)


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

    def _wants_json():
        return (
            request.path.startswith("/api/")
            or request.path == "/contact"
            or request.accept_mimetypes.best == "application/json"
            or request.is_json
        )

    @app.before_request
    def protect_state_changes():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        expected = session.get("_csrf_token")
        supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not expected or not supplied or not secrets.compare_digest(str(expected), str(supplied)):
            msg = "Your form session expired. Refresh the page and try again."
            if _wants_json():
                return jsonify({"success": False, "message": msg}), 400
            abort(400, description=msg)
        return None

    @app.template_filter("media_url")
    def media_url(value):
        if not value:
            return url_for("static", filename="images/prod-clay-handi.jpg")
        value = str(value).strip()
        if value.startswith(("https://", "http://")):
            return value
        value = value.replace("\\", "/").lstrip("/")
        if value.startswith("images/"):
            value = value[len("images/"):]
        return url_for("static", filename="images/" + value)

    @app.template_filter("inr")
    def format_inr(value):
        try:
            return f"₹{float(value or 0):,.2f}"
        except (TypeError, ValueError):
            return "₹0.00"

    @app.template_filter("inr_auto")
    def format_inr_auto(value):
        try:
            num = float(value or 0)
            if num == int(num):
                return f"₹{int(num):,}"
            return f"₹{num:,.2f}"
        except (TypeError, ValueError):
            return "₹0"

    @app.template_filter("payment_method_label")
    def payment_method_label(value):
        return PAYMENT_METHOD_LABELS.get(str(value or ""), str(value or "—"))

    @app.template_filter("payment_status_label")
    def payment_status_label(value):
        return PAYMENT_STATUS_LABELS.get(str(value or ""), str(value or "").replace("_", " ").title())

    @app.template_filter("order_status_label")
    def order_status_label(value):
        return ORDER_STATUS_LABELS.get(str(value or ""), str(value or "").replace("_", " ").title())

    @app.errorhandler(400)
    def handle_400(err):
        desc = getattr(err, "description", None) or "Invalid request. Please check your input and try again."
        if _wants_json():
            return jsonify({"success": False, "message": desc}), 400
        return render_template("error.html", error_code=400, error_title="Bad Request", error_message=desc), 400

    @app.errorhandler(403)
    def handle_403(err):
        desc = "You do not have permission to access this page."
        if _wants_json():
            return jsonify({"success": False, "message": desc}), 403
        return render_template("error.html", error_code=403, error_title="Access Denied", error_message=desc), 403

    @app.errorhandler(404)
    def handle_404(err):
        desc = "We could not find the page or product you are looking for."
        if _wants_json():
            return jsonify({"success": False, "message": desc}), 404
        return render_template("error.html", error_code=404, error_title="Page Not Found", error_message=desc), 404

    @app.errorhandler(405)
    def handle_405(err):
        desc = "That action is not allowed directly from this URL. Please use the buttons on the site."
        if _wants_json():
            return jsonify({"success": False, "message": desc}), 405
        return render_template("error.html", error_code=405, error_title="Method Not Allowed", error_message=desc), 405

    @app.errorhandler(500)
    def handle_500(err):
        app.logger.exception("Unhandled server error: %s", err)
        desc = "Something went wrong on our side. Please try again in a moment."
        if _wants_json():
            return jsonify({"success": False, "message": desc}), 500
        return render_template("error.html", error_code=500, error_title="Something Went Wrong", error_message=desc), 500

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):
            return err
        app.logger.exception("Unexpected error: %s", err)
        desc = "Something went wrong on our side. Please try again in a moment."
        if _wants_json():
            return jsonify({"success": False, "message": desc}), 500
        return render_template("error.html", error_code=500, error_title="Something Went Wrong", error_message=desc), 500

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
            if not customer:
                # Clear stale login session (e.g., if local DB was switched/restored)
                session.pop("customer_id", None)

        cart_token = session.get("cart_token")
        cart_count = StoreModel.get_cart_count(cart_token) if cart_token else 0
        settings = StoreModel.get_store_settings()

        return {
            "current_customer": customer,
            "cart_count": cart_count,
            "admin_username": session.get("admin_username", "Admin"),
            "active_db_engine": get_db_engine(),
            "store_shipping_minor": int(settings.get("shipping_minor") or 0),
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
