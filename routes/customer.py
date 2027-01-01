import re
import uuid
from flask import Blueprint, Response, render_template, request, redirect, url_for, session, flash, jsonify
from config import Config
from models.store_model import StoreModel
from services.invoice_service import generate_invoice_pdf
from services.payment_service import (
    ORDER_STATUS_LABELS,
    PAYMENT_STATUS_LABELS,
    build_upi_uri,
    calculate_cart_totals,
    generate_qr_svg,
    is_upi_ready,
)

customer_bp = Blueprint("customer", __name__)


def _get_session_token():
    if "cart_token" not in session:
        session["cart_token"] = str(uuid.uuid4())
        session.permanent = True
    return session["cart_token"]


@customer_bp.route("/")
def home():
    categories = StoreModel.get_categories()
    featured_products = StoreModel.get_featured_products(limit=8)
    return render_template(
        "customer/home.html",
        categories=categories,
        featured_products=featured_products,
    )


@customer_bp.route("/shop")
def shop():
    search_query = request.args.get("q", "").strip()[:100]
    cat_raw = request.args.get("category", "").strip()
    min_raw = request.args.get("min_price", "").strip()
    max_raw = request.args.get("max_price", "").strip()
    sort_by = request.args.get("sort", "newest").strip()
    if sort_by not in {"newest", "price_asc", "price_desc", "name_asc"}:
        sort_by = "newest"
    availability = request.args.get("availability", "all").strip().lower()
    if availability not in {"all", "in_stock", "out_of_stock"}:
        availability = "all"

    selected_category = int(cat_raw) if cat_raw.isdigit() else None
    try:
        min_price = max(0.0, float(min_raw)) if min_raw else None
    except ValueError:
        min_price = None
    try:
        max_price = max(0.0, float(max_raw)) if max_raw else None
    except ValueError:
        max_price = None
    if min_price is not None and max_price is not None and min_price > max_price:
        flash("Minimum price cannot be greater than maximum price.", "warning")
        min_price = max_price = None
        min_raw = max_raw = ""

    categories = StoreModel.get_categories()
    products = StoreModel.get_products(
        search=search_query,
        category_id=selected_category,
        min_price=min_price,
        max_price=max_price,
        availability=availability,
        sort_by=sort_by,
    )

    try:
        page = max(1, int(request.args.get("page", 1) or 1))
    except (TypeError, ValueError):
        page = 1
    per_page = 12
    total = len(products)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)
    paginated = products[(page - 1) * per_page: page * per_page]

    return render_template(
        "customer/shop.html",
        categories=categories,
        products=paginated,
        total_products=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
        search_query=search_query,
        selected_category=selected_category,
        min_price=min_raw,
        max_price=max_raw,
        sort_by=sort_by,
        availability=availability,
    )


@customer_bp.route("/product/<int:product_id>")
def product_detail(product_id):
    product = StoreModel.get_product_by_id(product_id)
    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("customer.shop"))

    related_products = StoreModel.get_related_products(product["category_id"], product_id, limit=4)
    reviews = StoreModel.get_product_reviews(product_id)
    reviewable_orders = []
    if session.get("customer_id"):
        reviewable_orders = StoreModel.get_reviewable_orders(session["customer_id"], product_id)
    review_count = len(reviews)
    average_rating = round(sum(review["rating"] for review in reviews) / review_count, 1) if review_count else 0
    return render_template(
        "customer/product_detail.html",
        product=product,
        related_products=related_products,
        reviews=reviews,
        reviewable_orders=reviewable_orders,
        review_count=review_count,
        average_rating=average_rating,
    )


@customer_bp.route("/product/<int:product_id>/review", methods=["POST"])
def submit_product_review(product_id):
    customer_id = session.get("customer_id")
    if not customer_id:
        flash("Please sign in to submit a product review.", "warning")
        return redirect(url_for("customer.login", next=url_for("customer.product_detail", product_id=product_id)))

    product = StoreModel.get_product_by_id(product_id)
    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("customer.shop"))

    try:
        order_id = int(request.form.get("order_id", "0"))
        rating = int(request.form.get("rating", "0"))
    except (TypeError, ValueError):
        flash("Please select a valid order and star rating.", "error")
        return redirect(url_for("customer.product_detail", product_id=product_id))

    ok, message = StoreModel.create_product_review(
        customer_id,
        order_id,
        product_id,
        rating,
        request.form.get("review_text", ""),
    )
    flash(message, "success" if ok else "error")
    return redirect(url_for("customer.product_detail", product_id=product_id))


@customer_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("customer_id"):
        return redirect(url_for("customer.home"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = None
        if not full_name or not email or not phone or not password:
            error = "All fields are required."
        elif not re.match(r"^[0-9]{10}$", phone):
            error = "Please enter a valid 10-digit mobile number."
        elif len(password) < 8 or len(password) > 128:
            error = "Password must be 8–128 characters long."
        elif not re.search(r"[A-Z]", password):
            error = "Password must include at least one uppercase letter."
        elif not re.search(r"[a-z]", password):
            error = "Password must include at least one lowercase letter."
        elif not re.search(r"[0-9]", password):
            error = "Password must include at least one number."
        elif not re.search(r"[^A-Za-z0-9]", password):
            error = "Password must include at least one special character."
        elif password != confirm_password:
            error = "Passwords do not match."

        if not error:
            cid, reg_err = StoreModel.register_customer(full_name, email, phone, password)
            if reg_err:
                error = reg_err
            else:
                session.permanent = True
                session["customer_id"] = cid
                flash("Welcome to CLAY CART! Your account has been created.", "success")
                return redirect(url_for("customer.home"))

        return render_template("customer/register.html", error=error, form=request.form)

    return render_template("customer/register.html", error=None, form={})


@customer_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("customer_id"):
        return redirect(url_for("customer.home"))

    next_url = request.args.get("next") or request.form.get("next") or url_for("customer.home")
    # Only allow same-site relative redirects after login.
    if not next_url.startswith("/") or next_url.startswith("//") or "\\" in next_url:
        next_url = url_for("customer.home")

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = StoreModel.authenticate_customer(email, password)
        if not user:
            return render_template(
                "customer/login.html",
                error="Invalid email or password.",
                email=email,
                next_url=next_url,
            )

        session.permanent = True
        session["customer_id"] = user["id"]
        token = _get_session_token()
        StoreModel.get_or_create_cart(token, user["id"])
        flash(f"Welcome back, {user['full_name']}!", "success")
        return redirect(next_url)

    return render_template("customer/login.html", error=None, email="", next_url=next_url)


@customer_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("customer_id", None)
    session.pop("cart_token", None)
    session.pop("last_order_id", None)
    session.pop("checkout_submission_token", None)
    flash("You have been logged out.", "success")
    return redirect(url_for("customer.home"))


@customer_bp.route("/cart")
def cart():
    token = _get_session_token()
    items = StoreModel.get_cart_items(token)
    settings = StoreModel.get_store_settings()
    totals = calculate_cart_totals(items, settings, discount_minor=0)
    cart_total = round(totals["subtotal_minor"] / 100.0, 2)
    return render_template(
        "customer/cart.html",
        cart_items=items,
        cart_total=cart_total,
        totals=totals,
        settings=settings,
    )


@customer_bp.route("/api/cart/add", methods=["POST"])
def api_cart_add():
    data = request.get_json(silent=True) or {}
    try:
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity", 1) or 1)
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid product or quantity.", "cart_count": StoreModel.get_cart_count(_get_session_token())}), 400
    token = _get_session_token()
    customer_id = session.get("customer_id")
    if customer_id and not StoreModel.get_customer_by_id(customer_id):
        session.pop("customer_id", None)
        customer_id = None

    ok, msg = StoreModel.add_to_cart(token, product_id, quantity, customer_id)
    count = StoreModel.get_cart_count(token)
    status = 200 if ok else 400
    return jsonify({"success": ok, "message": msg, "cart_count": count}), status


@customer_bp.route("/api/cart/update", methods=["POST"])
def api_cart_update():
    data = request.get_json(silent=True) or {}
    try:
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity", 1) or 1)
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid product or quantity."}), 400
    token = _get_session_token()

    ok, msg, item_subtotal = StoreModel.update_cart_item(token, product_id, quantity)
    items = StoreModel.get_cart_items(token)
    settings = StoreModel.get_store_settings()
    totals = calculate_cart_totals(items, settings, discount_minor=0)
    cart_total = round(totals["subtotal_minor"] / 100.0, 2)
    grand_total = round(totals["grand_total_minor"] / 100.0, 2)
    shipping_total = round(totals["shipping_minor"] / 100.0, 2)
    tax_total = round(totals["tax_minor"] / 100.0, 2)
    count = StoreModel.get_cart_count(token)
    status = 200 if ok else 400
    return jsonify({
        "success": ok,
        "message": msg,
        "item_subtotal": item_subtotal,
        "cart_total": cart_total,
        "shipping_total": shipping_total,
        "tax_total": tax_total,
        "grand_total": grand_total,
        "cart_count": count,
    }), status


@customer_bp.route("/api/cart/remove", methods=["POST"])
def api_cart_remove():
    data = request.get_json(silent=True) or {}
    try:
        product_id = int(data.get("product_id"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid product."}), 400
    token = _get_session_token()

    StoreModel.remove_cart_item(token, product_id)
    items = StoreModel.get_cart_items(token)
    settings = StoreModel.get_store_settings()
    totals = calculate_cart_totals(items, settings, discount_minor=0)
    cart_total = round(totals["subtotal_minor"] / 100.0, 2)
    grand_total = round(totals["grand_total_minor"] / 100.0, 2)
    shipping_total = round(totals["shipping_minor"] / 100.0, 2)
    tax_total = round(totals["tax_minor"] / 100.0, 2)
    count = StoreModel.get_cart_count(token)
    return jsonify({
        "success": True,
        "cart_total": cart_total,
        "shipping_total": shipping_total,
        "tax_total": tax_total,
        "grand_total": grand_total,
        "cart_count": count,
    })


def _can_view_order(order):
    if not order:
        return False
    if order["customer_id"] is not None:
        return order["customer_id"] == session.get("customer_id")
    return session.get("last_order_id") == order["id"]


@customer_bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    token = _get_session_token()
    items = StoreModel.get_cart_items(token)
    if not items:
        flash("Your cart is empty. Please add items before checkout.", "warning")
        return redirect(url_for("customer.shop"))

    settings = StoreModel.get_store_settings()
    upi_ready, upi_notice = is_upi_ready(settings)
    totals = calculate_cart_totals(items, settings, discount_minor=0)
    cart_total = round(totals["grand_total_minor"] / 100.0, 2)

    if request.method == "POST":
        # Prevent duplicate order submissions when user double-clicks or refreshes.
        submitted_token = request.form.get("submission_token", "").strip()
        expected_token = session.get("checkout_submission_token")
        if not expected_token or not submitted_token or submitted_token != expected_token:
            last_id = session.get("last_order_id")
            if last_id:
                return redirect(url_for("customer.order_success", order_id=last_id))
            flash("Your checkout session refreshed. Please review your order and submit again.", "warning")
            return redirect(url_for("customer.checkout"))

        customer_name = request.form.get("customer_name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        state = request.form.get("state", "").strip()
        pincode = request.form.get("pincode", "").strip()
        payment_method = request.form.get("payment_method", "cod").strip()
        if payment_method not in {"upi_qr", "cod"}:
            payment_method = "upi_qr" if upi_ready else "cod"

        error = None
        if not all([customer_name, phone, address, city, state, pincode]):
            error = "Please complete all required shipping fields."
        elif len(customer_name) < 2 or len(customer_name) > 120:
            error = "Please enter a valid recipient name."
        elif not re.match(r"^[0-9]{10}$", phone):
            error = "Please enter a valid 10-digit phone number."
        elif len(address) < 5 or len(address) > 400:
            error = "Please enter a complete street address."
        elif not re.match(r"^[0-9]{6}$", pincode):
            error = "Please enter a valid 6-digit PIN code."
        elif payment_method == "upi_qr" and not upi_ready:
            error = upi_notice or "UPI payment is currently unavailable."
        elif payment_method == "cod" and not bool(settings.get("cod_enabled")):
            error = "Cash on Delivery is currently disabled."

        if error:
            return render_template(
                "customer/checkout.html",
                cart_items=items,
                cart_total=cart_total,
                totals=totals,
                settings=settings,
                upi_ready=upi_ready,
                upi_notice=upi_notice,
                error=error,
                form=request.form,
                submission_token=expected_token,
                saved_addresses=StoreModel.get_customer_addresses(session.get("customer_id")) if session.get("customer_id") else [],
            )

        customer_id = session.get("customer_id")
        if customer_id and not StoreModel.get_customer_by_id(customer_id):
            session.pop("customer_id", None)
            customer_id = None

        order_id, order_err = StoreModel.place_order(
            session_token=token,
            customer_id=customer_id,
            shipping_data={
                "customer_name": customer_name,
                "phone": phone,
                "address": address,
                "city": city,
                "state": state,
                "pincode": pincode,
            },
            payment_method=payment_method,
        )

        if order_err:
            # Refresh cart items in case stock changed while on checkout page
            fresh_items = StoreModel.get_cart_items(token)
            fresh_totals = calculate_cart_totals(fresh_items, settings, discount_minor=0) if fresh_items else totals
            return render_template(
                "customer/checkout.html",
                cart_items=fresh_items or items,
                cart_total=round(fresh_totals["grand_total_minor"] / 100.0, 2),
                totals=fresh_totals,
                settings=settings,
                upi_ready=upi_ready,
                upi_notice=upi_notice,
                error=order_err,
                form=request.form,
                submission_token=expected_token,
                saved_addresses=StoreModel.get_customer_addresses(customer_id) if customer_id else [],
            )

        session.pop("checkout_submission_token", None)
        session["last_order_id"] = order_id
        return redirect(url_for("customer.order_success", order_id=order_id))

    submission_token = uuid.uuid4().hex
    session["checkout_submission_token"] = submission_token
    return render_template(
        "customer/checkout.html",
        cart_items=items,
        cart_total=cart_total,
        totals=totals,
        settings=settings,
        upi_ready=upi_ready,
        upi_notice=upi_notice,
        error=None,
        form={},
        submission_token=submission_token,
        saved_addresses=StoreModel.get_customer_addresses(session.get("customer_id")) if session.get("customer_id") else [],
    )


@customer_bp.route("/order-confirmation/<int:order_id>")
def order_confirmation(order_id):
    return redirect(url_for("customer.order_success", order_id=order_id))


@customer_bp.route("/order/success/<int:order_id>")
def order_success(order_id):
    order, order_items = StoreModel.get_order_details(order_id)
    if not _can_view_order(order):
        return render_template(
            "customer/order_confirmation.html",
            order=None,
            order_items=[],
            order_error="We could not locate this order. Please contact support.",
        )

    settings = StoreModel.get_store_settings()
    upi_ready, upi_notice = is_upi_ready(settings)
    upi_uri = None
    qr_svg = None
    if order.get("payment_method") == "upi_qr" and upi_ready and order.get("payment_status") not in ("paid", "refunded"):
        upi_uri = build_upi_uri(order, settings)
        qr_svg = generate_qr_svg(upi_uri)

    return render_template(
        "customer/order_confirmation.html",
        order=order,
        order_items=order_items,
        order_error=None,
        settings=settings,
        upi_ready=upi_ready,
        upi_notice=upi_notice,
        upi_uri=upi_uri,
        qr_svg=qr_svg,
        order_status_labels=ORDER_STATUS_LABELS,
        payment_status_labels=PAYMENT_STATUS_LABELS,
    )


@customer_bp.route("/order/success/<int:order_id>/utr", methods=["POST"])
def submit_customer_utr(order_id):
    order, _ = StoreModel.get_order_details(order_id)
    if not _can_view_order(order):
        flash("Order not found.", "error")
        return redirect(url_for("customer.shop"))

    utr = request.form.get("utr", "").strip()
    ok, msg = StoreModel.submit_customer_utr(order_id, utr)
    flash(msg, "success" if ok else "error")
    return redirect(url_for("customer.order_success", order_id=order_id))


@customer_bp.route("/order/<int:order_id>/invoice.pdf")
def download_customer_invoice(order_id):
    order, order_items = StoreModel.get_order_details(order_id)
    if not _can_view_order(order):
        flash("Order not found.", "error")
        return redirect(url_for("customer.shop"))
    if order.get("payment_status") != "paid":
        flash("Your invoice unlocks after payment is confirmed.", "error")
        return redirect(url_for("customer.order_success", order_id=order_id))

    settings = StoreModel.get_store_settings()
    pdf_bytes = generate_invoice_pdf(order, order_items, settings)
    order_number = order.get("order_number") or f"CC-{order['id']:05d}"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="ClayCart-Invoice-{order_number}.pdf"'},
    )


@customer_bp.route("/api/orders/<int:order_id>/status")
def order_status_api(order_id):
    order, _ = StoreModel.get_order_details(order_id)
    if not _can_view_order(order):
        return jsonify({"error": "Not found"}), 404
    return jsonify({
        "id": order["id"],
        "order_number": order.get("order_number") or f"CC-{order['id']:05d}",
        "order_status": order["order_status"],
        "payment_status": order["payment_status"],
        "customer_utr": order.get("customer_utr") or "",
    })


@customer_bp.route("/account", methods=["GET", "POST"])
def account():
    customer_id = session.get("customer_id")
    if not customer_id:
        flash("Please sign in to open your account.", "warning")
        return redirect(url_for("customer.login", next=url_for("customer.account")))
    customer = StoreModel.get_customer_by_id(customer_id)
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        if not full_name or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) or not re.match(r"^[0-9]{10}$", phone):
            flash("Enter a valid name, email address and 10-digit phone number.", "error")
        else:
            ok, message = StoreModel.update_customer_profile(customer_id, full_name, email, phone)
            flash(message, "success" if ok else "error")
        return redirect(url_for("customer.account"))
    return render_template("customer/account.html", customer=customer, addresses=StoreModel.get_customer_addresses(customer_id))


@customer_bp.route("/account/password", methods=["POST"])
def account_password():
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("customer.login"))
    old = request.form.get("current_password", "")
    new = request.form.get("new_password", "")
    confirm = request.form.get("confirm_password", "")
    if new != confirm:
        flash("New passwords do not match.", "error")
    elif not (8 <= len(new) <= 128) or not re.search(r"[A-Z]", new) or not re.search(r"[a-z]", new) or not re.search(r"[0-9]", new) or not re.search(r"[^A-Za-z0-9]", new):
        flash("Use 8–128 characters with uppercase, lowercase, a number and a special character.", "error")
    else:
        ok, message = StoreModel.change_customer_password(customer_id, old, new)
        flash(message, "success" if ok else "error")
    return redirect(url_for("customer.account"))


@customer_bp.route("/account/addresses/save", methods=["POST"])
def account_address_save():
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("customer.login"))
    fields = [request.form.get(k, "").strip() for k in ("label", "recipient", "phone", "address", "city", "state", "pincode")]
    label, recipient, phone, address, city, state, pincode = fields
    address_id = request.form.get("address_id", "").strip()
    if not all(fields) or not re.match(r"^[0-9]{10}$", phone) or not re.match(r"^[0-9]{6}$", pincode):
        flash("Complete all address fields with a valid 10-digit phone and 6-digit PIN code.", "error")
    else:
        ok, message = StoreModel.save_customer_address(customer_id, label, recipient, phone, address, city, state, pincode, int(address_id) if address_id.isdigit() else None)
        flash(message, "success" if ok else "error")
    return redirect(url_for("customer.account"))


@customer_bp.route("/account/addresses/<int:address_id>/delete", methods=["POST"])
def account_address_delete(address_id):
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("customer.login"))
    StoreModel.delete_customer_address(customer_id, address_id)
    flash("Address deleted.", "success")
    return redirect(url_for("customer.account"))


@customer_bp.route("/orders")
def my_orders():
    customer_id = session.get("customer_id")
    if not customer_id:
        flash("Please sign in to view your orders.", "warning")
        return redirect(url_for("customer.login", next=url_for("customer.my_orders")))

    orders = StoreModel.get_customer_orders(customer_id)
    return render_template(
        "customer/orders.html",
        orders=orders,
        order_status_labels=ORDER_STATUS_LABELS,
        payment_status_labels=PAYMENT_STATUS_LABELS,
    )


@customer_bp.route("/buy-now/<int:product_id>", methods=["POST"])
def buy_now(product_id):
    product = StoreModel.get_product_by_id(product_id)
    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("customer.shop"))
    if product["stock_quantity"] <= 0:
        flash("This product is currently out of stock.", "error")
        return redirect(url_for("customer.product_detail", product_id=product_id))

    token = _get_session_token()
    customer_id = session.get("customer_id")
    if customer_id and not StoreModel.get_customer_by_id(customer_id):
        session.pop("customer_id", None)
        customer_id = None

    try:
        quantity = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(1, min(quantity, int(product["stock_quantity"])))

    StoreModel.clear_cart(token)
    ok, message = StoreModel.add_to_cart(token, product_id, quantity, customer_id)
    if not ok:
        flash(message, "error")
        return redirect(url_for("customer.product_detail", product_id=product_id))
    return redirect(url_for("customer.checkout"))


@customer_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
def cancel_order(order_id):
    customer_id = session.get("customer_id")
    if not customer_id:
        flash("Please sign in to manage your orders.", "warning")
        return redirect(url_for("customer.login"))
    ok, message = StoreModel.cancel_customer_order(order_id, customer_id)
    flash(message, "success" if ok else "error")
    return redirect(url_for("customer.my_orders"))


@customer_bp.route("/track-order", methods=["GET", "POST"])
def track_order():
    order = None
    order_items = []
    order_ref = request.form.get("order_id", "").strip() if request.method == "POST" else ""
    phone = request.form.get("phone", "").strip() if request.method == "POST" else ""
    error = None
    if request.method == "POST":
        raw_id = order_ref.upper().lstrip("#").replace("CC-", "").strip()
        if not raw_id.isdigit() or not re.fullmatch(r"[0-9]{10}", phone):
            error = "Enter a valid order number (e.g., CC-00001) and 10-digit checkout phone number."
        else:
            candidate, items = StoreModel.get_order_details(int(raw_id))
            if candidate and (candidate.get("phone") or "").strip() == phone:
                order, order_items = candidate, items
                order["order_status"] = ORDER_STATUS_LABELS.get(str(order.get("order_status", "")), order.get("order_status"))
                order["payment_status"] = PAYMENT_STATUS_LABELS.get(str(order.get("payment_status", "")), str(order.get("payment_status", "")).replace("_", " ").title())
            else:
                error = "We could not find an order matching those details."
    return render_template("customer/track_order.html", order=order, order_items=order_items,
                           order_ref=order_ref, phone=phone, error=error)


@customer_bp.route("/wishlist")
def wishlist():
    customer_id = session.get("customer_id")
    if not customer_id:
        flash("Please sign in to view your wishlist.", "warning")
        return redirect(url_for("customer.login", next=url_for("customer.wishlist")))
    return render_template("customer/wishlist.html", items=StoreModel.get_customer_wishlist(customer_id))


@customer_bp.route("/api/wishlist/toggle", methods=["POST"])
def wishlist_toggle():
    customer_id = session.get("customer_id")
    if not customer_id:
        return jsonify({"success": False, "message": "Please sign in to use your wishlist."}), 401
    data = request.get_json(silent=True) or {}
    try:
        product_id = int(data.get("product_id", 0))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid product."}), 400
    ok, message, saved = StoreModel.toggle_wishlist(customer_id, product_id)
    return jsonify({"success": ok, "message": message, "saved": saved}), (200 if ok else 400)


@customer_bp.route("/contact", methods=["POST"])
def contact_message():
    data = request.get_json(silent=True) or request.form
    name = str(data.get("cname", "")).strip()
    email = str(data.get("cemail", "")).strip()
    phone = str(data.get("cphone", "")).strip()
    topic = str(data.get("ctopic", "General Question")).strip()[:120]
    message = str(data.get("cmessage", "")).strip()
    if not name or len(name) > 120 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 190 or len(message) < 5 or len(message) > 5000:
        return jsonify({"success": False, "message": "Please enter a valid name, email and message (5–5,000 characters)."}), 400
    StoreModel.create_contact_message(name, email, phone, topic, message)
    return jsonify({"success": True, "message": "Thank you. Your message has been sent to the Clay Cart team."})
