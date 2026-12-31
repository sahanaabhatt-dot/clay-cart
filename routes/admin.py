import os
import secrets
from functools import wraps
from flask import Blueprint, Response, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from config import Config
from models.store_model import StoreModel
from services.invoice_service import generate_invoice_pdf
from services.payment_service import (
    ORDER_STATUSES,
    ORDER_STATUS_LABELS,
    PAYMENT_STATUS_LABELS,
    is_upi_ready,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please sign in as an administrator to access the dashboard.", "warning")
            return redirect(url_for("admin.login"))
        return f(*args, **kwargs)
    return decorated


def _get_available_images():
    img_dir = Config.UPLOAD_FOLDER
    if not os.path.isdir(img_dir):
        return ["prod-clay-handi.jpg"]
    files = []
    for root, _dirs, filenames in os.walk(img_dir):
        for f in filenames:
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                rel = os.path.relpath(os.path.join(root, f), img_dir).replace("\\", "/")
                files.append(rel)
    return sorted(files) if files else ["prod-clay-handi.jpg"]


def _handle_image_upload(file_storage, fallback_name):
    if not file_storage or not file_storage.filename:
        return fallback_name

    ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    if ext not in Config.ALLOWED_EXTENSIONS:
        flash("Invalid image format.", "error")
        return fallback_name

    if all([
        Config.CLOUDINARY_CLOUD_NAME,
        Config.CLOUDINARY_API_KEY,
        Config.CLOUDINARY_API_SECRET
    ]):
        try:
            import cloudinary
            import cloudinary.uploader

            cloudinary.config(
                cloud_name=Config.CLOUDINARY_CLOUD_NAME,
                api_key=Config.CLOUDINARY_API_KEY,
                api_secret=Config.CLOUDINARY_API_SECRET,
                secure=True
            )

            file_storage.stream.seek(0)
            result = cloudinary.uploader.upload(
                file_storage.stream,
                folder="clay-cart/uploads",
                resource_type="image"
            )
            return result["secure_url"]

        except Exception:
            flash("Cloudinary upload failed. Please try again.", "error")
            return fallback_name

    filename = secure_filename(file_storage.filename)
    filename = f"{secrets.token_hex(4)}_{filename}"
    try:
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        file_storage.save(os.path.join(Config.UPLOAD_FOLDER, filename))
        return filename
    except OSError:
        flash("Image upload failed.", "error")
        return fallback_name

@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_id"):
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = StoreModel.authenticate_admin(username, password)
        if not admin:
            return render_template("admin/login.html", error="Invalid administrator credentials.", username=username)

        session.permanent = True
        session["admin_id"] = admin["id"]
        session["admin_username"] = admin["username"]
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/login.html", error=None, username="")


@admin_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    flash("Administrator logged out.", "success")
    return redirect(url_for("admin.login"))


@admin_bp.route("/")
@admin_required
def index():
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    data = StoreModel.get_admin_dashboard_data()
    return render_template("admin/dashboard.html", **data)


@admin_bp.route("/products")
@admin_required
def products():
    all_products = StoreModel.get_products(sort_by="newest")
    return render_template("admin/products.html", products=all_products)


@admin_bp.route("/products/add", methods=["GET", "POST"])
@admin_required
def add_product():
    categories = StoreModel.get_categories()
    available_images = _get_available_images()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category_id = request.form.get("category_id", "")
        description = request.form.get("description", "").strip()
        clay_type = request.form.get("clay_type", "Natural Red Terracotta").strip()
        price_raw = request.form.get("price", "0")
        stock_raw = request.form.get("stock_quantity", "0")
        selected_image = request.form.get("image_url", "prod-clay-handi.jpg")

        try:
            price = float(price_raw)
            stock_quantity = int(stock_raw)
            cat_id_int = int(category_id)
        except ValueError:
            return render_template(
                "admin/product_form.html",
                product=None,
                categories=categories,
                available_images=available_images,
                form=request.form,
                error="Please provide valid numeric values for category, price, and stock.",
            )

        if not name or not description or price <= 0 or stock_quantity < 0:
            return render_template(
                "admin/product_form.html",
                product=None,
                categories=categories,
                available_images=available_images,
                form=request.form,
                error="Product name, description, positive price, and non-negative stock are required.",
            )

        final_image = _handle_image_upload(request.files.get("image_file"), selected_image)
        StoreModel.create_product(name, cat_id_int, description, clay_type, price, stock_quantity, final_image)
        flash(f"Product '{name}' added successfully.", "success")
        return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        product=None,
        categories=categories,
        available_images=available_images,
        form={},
        error=None,
    )


@admin_bp.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):
    product = StoreModel.get_product_by_id(product_id)
    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("admin.products"))

    categories = StoreModel.get_categories()
    available_images = _get_available_images()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category_id = request.form.get("category_id", "")
        description = request.form.get("description", "").strip()
        clay_type = request.form.get("clay_type", "Natural Red Terracotta").strip()
        price_raw = request.form.get("price", "0")
        stock_raw = request.form.get("stock_quantity", "0")
        selected_image = request.form.get("image_url", product["image_url"])

        try:
            price = float(price_raw)
            stock_quantity = int(stock_raw)
            cat_id_int = int(category_id)
        except ValueError:
            return render_template(
                "admin/product_form.html",
                product=product,
                categories=categories,
                available_images=available_images,
                form=request.form,
                error="Please provide valid numeric values for category, price, and stock.",
            )

        if not name or not description or price <= 0 or stock_quantity < 0:
            return render_template(
                "admin/product_form.html",
                product=product,
                categories=categories,
                available_images=available_images,
                form=request.form,
                error="Product name, description, positive price, and non-negative stock are required.",
            )

        final_image = _handle_image_upload(request.files.get("image_file"), selected_image)
        StoreModel.update_product(product_id, name, cat_id_int, description, clay_type, price, stock_quantity, final_image)
        flash(f"Product '{name}' updated successfully.", "success")
        return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        product=product,
        categories=categories,
        available_images=available_images,
        form={},
        error=None,
    )


@admin_bp.route("/products/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    ok, msg = StoreModel.delete_product(product_id)
    flash(msg, "success" if ok else "error")
    return redirect(url_for("admin.products"))


@admin_bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    available_images = _get_available_images()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        selected_image = request.form.get("image_file", "categories/cat-clay-pots.jpg")
        if not name or not description:
            flash("Category name and description are required.", "error")
        else:
            final_image = _handle_image_upload(request.files.get("image_file_upload"), selected_image)
            try:
                StoreModel.create_category(name, description, final_image)
                flash(f"Category '{name}' created.", "success")
            except Exception:
                flash("A category with that name already exists.", "error")
        return redirect(url_for("admin.categories"))

    cats = StoreModel.get_categories()
    return render_template("admin/categories.html", categories=cats, edit_cat=None, available_images=available_images)


@admin_bp.route("/categories/edit/<int:category_id>", methods=["GET", "POST"])
@admin_required
def edit_category(category_id):
    edit_cat = StoreModel.get_category_by_id(category_id)
    if not edit_cat:
        flash("Category not found.", "error")
        return redirect(url_for("admin.categories"))

    available_images = _get_available_images()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        selected_image = request.form.get("image_file", edit_cat.get("image_file") or "categories/cat-clay-pots.jpg")
        if not name or not description:
            flash("Category name and description are required.", "error")
        else:
            final_image = _handle_image_upload(request.files.get("image_file_upload"), selected_image)
            StoreModel.update_category(category_id, name, description, final_image)
            flash(f"Category '{name}' updated.", "success")
            return redirect(url_for("admin.categories"))

    cats = StoreModel.get_categories()
    return render_template("admin/categories.html", categories=cats, edit_cat=edit_cat, available_images=available_images)


@admin_bp.route("/categories/delete/<int:category_id>", methods=["POST"])
@admin_required
def delete_category(category_id):
    ok, msg = StoreModel.delete_category(category_id)
    flash(msg, "success" if ok else "error")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/inventory")
@admin_required
def inventory():
    all_products = StoreModel.get_products(sort_by="name_asc")
    return render_template("admin/inventory.html", products=all_products)


@admin_bp.route("/inventory/update/<int:product_id>", methods=["POST"])
@admin_required
def update_inventory(product_id):
    try:
        stock_qty = int(request.form.get("stock_quantity", "0"))
    except ValueError:
        flash("Invalid stock quantity.", "error")
        return redirect(url_for("admin.inventory"))

    ok, msg = StoreModel.update_stock(product_id, stock_qty)
    flash(msg, "success" if ok else "error")
    return redirect(url_for("admin.inventory"))


@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        upi_enabled = request.form.get("upi_enabled") == "on"
        upi_id = request.form.get("upi_id", "").strip()
        upi_payee_name = request.form.get("upi_payee_name", "").strip()
        cod_enabled = request.form.get("cod_enabled") == "on"
        currency = request.form.get("currency", "INR").strip().upper()
        shipping_rupees = request.form.get("shipping_rupees", "0").strip()
        tax_percent = request.form.get("tax_percent", "0").strip()
        try:
            shipping_minor = int(round(float(shipping_rupees or 0) * 100))
            tax_rate_bps = int(round(float(tax_percent or 0) * 100))
        except ValueError:
            flash("Shipping and tax must be valid numbers.", "error")
            return redirect(url_for("admin.settings"))

        ok, msg = StoreModel.update_store_settings(
            upi_enabled=upi_enabled,
            upi_id=upi_id,
            upi_payee_name=upi_payee_name,
            cod_enabled=cod_enabled,
            currency=currency,
            shipping_minor=shipping_minor,
            tax_rate_bps=tax_rate_bps,
        )
        flash(msg, "success" if ok else "error")
        return redirect(url_for("admin.settings"))

    store_settings = StoreModel.get_store_settings()
    upi_ok, upi_notice = is_upi_ready(store_settings)
    return render_template(
        "admin/settings.html",
        settings=store_settings,
        upi_ready=upi_ok,
        upi_notice=upi_notice,
    )


@admin_bp.route("/orders")
@admin_required
def orders():
    all_orders = StoreModel.get_all_orders_admin()
    return render_template(
        "admin/orders.html",
        orders=all_orders,
        order_statuses=ORDER_STATUSES,
        order_status_labels=ORDER_STATUS_LABELS,
        payment_status_labels=PAYMENT_STATUS_LABELS,
        settings=StoreModel.get_store_settings(),
    )


@admin_bp.route("/reviews")
@admin_required
def reviews():
    all_reviews = StoreModel.get_all_reviews_admin()
    return render_template("admin/reviews.html", reviews=all_reviews)


@admin_bp.route("/reviews/<int:review_id>/status", methods=["POST"])
@admin_required
def update_review_status(review_id):
    status = request.form.get("status", "")
    ok, message = StoreModel.update_review_status(review_id, status)
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin.reviews"))


@admin_bp.route("/orders/update/<int:order_id>", methods=["POST"])
@admin_required
def update_order_status(order_id):
    order_status = request.form.get("order_status", "order_placed")
    ok, message = StoreModel.update_order_status(order_id, order_status)
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin.orders"))


@admin_bp.route("/orders/verify-upi/<int:order_id>", methods=["POST"])
@admin_required
def verify_upi_payment(order_id):
    ok, message = StoreModel.verify_upi_payment(order_id)
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin.orders"))


@admin_bp.route("/orders/reject-upi/<int:order_id>", methods=["POST"])
@admin_required
def reject_upi_payment(order_id):
    ok, message = StoreModel.reject_upi_payment(order_id)
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin.orders"))




@admin_bp.route("/orders/confirm-cod-collected/<int:order_id>", methods=["POST"])
@admin_required
def confirm_cod_collected(order_id):
    ok, message = StoreModel.confirm_cod_collected(order_id)
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin.orders"))


@admin_bp.route("/orders/confirm-refund/<int:order_id>", methods=["POST"])
@admin_required
def confirm_refund(order_id):
    ok, message = StoreModel.confirm_refund(order_id)
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin.orders"))


@admin_bp.route("/orders/<int:order_id>/invoice.pdf")
@admin_required
def download_invoice(order_id):
    order, order_items = StoreModel.get_order_details(order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for("admin.orders"))
    if order.get("payment_status") != "paid":
        flash("Bill unlocks only after payment completion (payment_status = paid).", "error")
        return redirect(url_for("admin.orders"))
    settings = StoreModel.get_store_settings()
    pdf_bytes = generate_invoice_pdf(order, order_items, settings)
    order_number = order.get("order_number") or f"CC-{order['id']:05d}"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="MMS-Invoice-{order_number}.pdf"'},
    )


@admin_bp.route("/messages")
@admin_required
def messages():
    return render_template("admin/messages.html", messages=StoreModel.get_contact_messages())


@admin_bp.route("/messages/<int:message_id>/status", methods=["POST"])
@admin_required
def update_message_status(message_id):
    ok, message = StoreModel.update_contact_message_status(message_id, request.form.get("status", ""))
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin.messages"))


@admin_bp.route("/messages/<int:message_id>/delete", methods=["POST"])
@admin_required
def delete_message(message_id):
    StoreModel.delete_contact_message(message_id)
    flash("Message deleted.", "success")
    return redirect(url_for("admin.messages"))
