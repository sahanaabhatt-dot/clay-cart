import logging
import secrets
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import query_all, query_one, execute_query, get_connection, get_db_engine
from services.payment_service import (
    ORDER_STATUSES,
    ORDER_STATUS_LABELS,
    calculate_cart_totals,
    can_advance_to_status,
    is_upi_ready,
    is_valid_upi_id,
)

logger = logging.getLogger(__name__)


class StoreModel:
    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------
    @staticmethod
    def get_categories():
        return query_all(
            """SELECT c.*, COUNT(p.id) AS product_count
               FROM categories c
               LEFT JOIN products p ON p.category_id = c.id
               GROUP BY c.id
               ORDER BY c.id ASC"""
        )

    @staticmethod
    def get_category_by_id(category_id):
        return query_one("SELECT * FROM categories WHERE id = %s", (category_id,))

    @staticmethod
    def create_category(name, description, image_file="prod-clay-handi.jpg"):
        return execute_query(
            "INSERT INTO categories (name, description, image_file) VALUES (%s, %s, %s)",
            (name.strip(), description.strip(), image_file),
        )

    @staticmethod
    def update_category(category_id, name, description, image_file=None):
        if image_file:
            execute_query(
                "UPDATE categories SET name = %s, description = %s, image_file = %s WHERE id = %s",
                (name.strip(), description.strip(), image_file, category_id),
            )
        else:
            execute_query(
                "UPDATE categories SET name = %s, description = %s WHERE id = %s",
                (name.strip(), description.strip(), category_id),
            )

    @staticmethod
    def delete_category(category_id):
        linked = query_one("SELECT COUNT(*) AS cnt FROM products WHERE category_id = %s", (category_id,))
        if linked and linked["cnt"] > 0:
            return False, "Cannot delete category because it still contains products."
        execute_query("DELETE FROM categories WHERE id = %s", (category_id,))
        return True, "Category deleted successfully."

    # ------------------------------------------------------------------
    # Products
    # ------------------------------------------------------------------
    @staticmethod
    def get_featured_products(limit=4):
        return query_all(
            """SELECT p.*, c.name AS category_name
               FROM products p
               JOIN categories c ON p.category_id = c.id
               ORDER BY p.is_featured DESC, p.id ASC
               LIMIT %s""",
            (limit,),
        )

    @staticmethod
    def get_products(search="", category_id=None, min_price=None, max_price=None, availability="all", sort_by="newest"):
        sql = """SELECT p.*, c.name AS category_name
                 FROM products p
                 JOIN categories c ON p.category_id = c.id
                 WHERE 1=1"""
        params = []

        if search:
            sql += " AND (LOWER(p.name) LIKE %s OR LOWER(p.description) LIKE %s OR LOWER(c.name) LIKE %s)"
            pattern = f"%{search.lower()}%"
            params.extend([pattern, pattern, pattern])

        if category_id:
            sql += " AND p.category_id = %s"
            params.append(category_id)

        if min_price is not None:
            sql += " AND p.price >= %s"
            params.append(min_price)

        if max_price is not None:
            sql += " AND p.price <= %s"
            params.append(max_price)

        if availability == "in_stock":
            sql += " AND p.stock_quantity > 0"
        elif availability == "out_of_stock":
            sql += " AND p.stock_quantity <= 0"

        order_map = {
            "newest": "p.is_featured DESC, p.id DESC",
            "price_asc": "p.price ASC, p.id DESC",
            "price_desc": "p.price DESC, p.id DESC",
            "name_asc": "p.name ASC",  # retained for admin inventory ordering
        }
        sql += f" ORDER BY {order_map.get(sort_by, order_map['newest'])}"
        return query_all(sql, tuple(params))

    @staticmethod
    def get_product_by_id(product_id):
        return query_one(
            """SELECT p.*, c.name AS category_name
               FROM products p
               JOIN categories c ON p.category_id = c.id
               WHERE p.id = %s""",
            (product_id,),
        )

    @staticmethod
    def get_related_products(category_id, exclude_product_id, limit=4):
        return query_all(
            """SELECT p.*, c.name AS category_name
               FROM products p
               JOIN categories c ON p.category_id = c.id
               WHERE p.category_id = %s AND p.id != %s
               ORDER BY p.id ASC
               LIMIT %s""",
            (category_id, exclude_product_id, limit),
        )

    @staticmethod
    def create_product(name, category_id, description, clay_type, price, stock_quantity, image_url):
        pid = execute_query(
            """INSERT INTO products (category_id, name, description, clay_type, price, stock_quantity, image_url)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (category_id, name.strip(), description.strip(), clay_type.strip(), price, stock_quantity, image_url),
        )
        execute_query(
            "INSERT INTO inventory (product_id, available_stock, low_stock_threshold) VALUES (%s, %s, %s)",
            (pid, stock_quantity, 5),
        )
        return pid

    @staticmethod
    def update_product(product_id, name, category_id, description, clay_type, price, stock_quantity, image_url):
        execute_query(
            """UPDATE products
               SET category_id = %s, name = %s, description = %s, clay_type = %s,
                   price = %s, stock_quantity = %s, image_url = %s
               WHERE id = %s""",
            (category_id, name.strip(), description.strip(), clay_type.strip(), price, stock_quantity, image_url, product_id),
        )
        inv = query_one("SELECT id FROM inventory WHERE product_id = %s", (product_id,))
        if inv:
            execute_query("UPDATE inventory SET available_stock = %s WHERE product_id = %s", (stock_quantity, product_id))
        else:
            execute_query("INSERT INTO inventory (product_id, available_stock) VALUES (%s, %s)", (product_id, stock_quantity))

    @staticmethod
    def delete_product(product_id):
        used = query_one("SELECT COUNT(*) AS cnt FROM order_items WHERE product_id = %s", (product_id,))
        if used and used["cnt"] > 0:
            return False, "Cannot delete product because it is linked to existing customer orders."
        execute_query("DELETE FROM products WHERE id = %s", (product_id,))
        return True, "Product deleted successfully."

    @staticmethod
    def update_stock(product_id, stock_quantity):
        if stock_quantity < 0:
            return False, "Stock quantity cannot be negative."
        execute_query("UPDATE products SET stock_quantity = %s WHERE id = %s", (stock_quantity, product_id))
        inv = query_one("SELECT id FROM inventory WHERE product_id = %s", (product_id,))
        if inv:
            execute_query("UPDATE inventory SET available_stock = %s WHERE product_id = %s", (stock_quantity, product_id))
        else:
            execute_query("INSERT INTO inventory (product_id, available_stock) VALUES (%s, %s)", (product_id, stock_quantity))
        return True, "Inventory updated successfully."

    # ------------------------------------------------------------------
    # Customer & Admin Auth
    # ------------------------------------------------------------------
    @staticmethod
    def register_customer(full_name, email, phone, password):
        existing = query_one("SELECT id FROM customers WHERE email = %s", (email.strip().lower(),))
        if existing:
            return None, "An account with this email already exists."
        pw_hash = generate_password_hash(password)
        cid = execute_query(
            "INSERT INTO customers (full_name, email, phone, password_hash) VALUES (%s, %s, %s, %s)",
            (full_name.strip(), email.strip().lower(), phone.strip(), pw_hash),
        )
        return cid, None

    @staticmethod
    def authenticate_customer(email, password):
        user = query_one("SELECT * FROM customers WHERE email = %s", (email.strip().lower(),))
        if user and check_password_hash(user["password_hash"], password):
            return user
        return None

    @staticmethod
    def get_customer_by_id(customer_id):
        return query_one("SELECT id, full_name, email, phone, created_at FROM customers WHERE id = %s", (customer_id,))

    @staticmethod
    def update_customer_profile(customer_id, full_name, email, phone):
        existing = query_one("SELECT id FROM customers WHERE LOWER(email) = %s AND id != %s", (email.strip().lower(), customer_id))
        if existing:
            return False, "That email address is already used by another account."
        execute_query("UPDATE customers SET full_name = %s, email = %s, phone = %s WHERE id = %s", (full_name.strip(), email.strip().lower(), phone.strip(), customer_id))
        return True, "Your profile has been updated."

    @staticmethod
    def change_customer_password(customer_id, old_password, new_password):
        user = query_one("SELECT password_hash FROM customers WHERE id = %s", (customer_id,))
        if not user or not check_password_hash(user["password_hash"], old_password):
            return False, "Your current password is incorrect."
        import re
        if not (8 <= len(new_password) <= 128):
            return False, "Password must be 8–128 characters long."
        if not re.search(r"[A-Z]", new_password):
            return False, "Password must include at least one uppercase letter."
        if not re.search(r"[a-z]", new_password):
            return False, "Password must include at least one lowercase letter."
        if not re.search(r"[0-9]", new_password):
            return False, "Password must include at least one number."
        if not re.search(r"[^A-Za-z0-9]", new_password):
            return False, "Password must include at least one special character."
        execute_query("UPDATE customers SET password_hash = %s WHERE id = %s", (generate_password_hash(new_password), customer_id))
        return True, "Your password has been changed."

    @staticmethod
    def get_customer_addresses(customer_id):
        return query_all("SELECT * FROM customer_addresses WHERE customer_id = %s ORDER BY is_default DESC, id DESC", (customer_id,))

    @staticmethod
    def save_customer_address(customer_id, label, recipient, phone, address, city, state, pincode, address_id=None):
        if address_id:
            owned = query_one("SELECT id FROM customer_addresses WHERE id = %s AND customer_id = %s", (address_id, customer_id))
            if not owned:
                return False, "Address not found."
            execute_query("UPDATE customer_addresses SET label=%s, recipient=%s, phone=%s, address=%s, city=%s, state=%s, pincode=%s WHERE id=%s AND customer_id=%s", (label, recipient, phone, address, city, state, pincode, address_id, customer_id))
            return True, "Address updated successfully."
        execute_query("INSERT INTO customer_addresses (customer_id,label,recipient,phone,address,city,state,pincode) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", (customer_id,label,recipient,phone,address,city,state,pincode))
        return True, "Address saved successfully."

    @staticmethod
    def delete_customer_address(customer_id, address_id):
        execute_query("DELETE FROM customer_addresses WHERE id = %s AND customer_id = %s", (address_id, customer_id))

    @staticmethod
    def authenticate_admin(username, password):
        admin = query_one("SELECT * FROM administrators WHERE LOWER(username) = %s", (username.strip().lower(),))
        if admin and check_password_hash(admin["password_hash"], password):
            return admin
        return None

    # ------------------------------------------------------------------
    # Persistent Cart
    # ------------------------------------------------------------------
    @staticmethod
    def get_or_create_cart(session_token, customer_id=None):
        # A browser may retain an old login session after the local database is
        # reset or switched. Never attach a cart to a customer row that no
        # longer exists; that would trigger a foreign-key error.
        if customer_id is not None:
            customer = query_one("SELECT id FROM customers WHERE id = %s", (customer_id,))
            if not customer:
                customer_id = None
        cart = query_one("SELECT * FROM carts WHERE session_token = %s", (session_token,))
        if cart:
            if customer_id and not cart["customer_id"]:
                execute_query("UPDATE carts SET customer_id = %s WHERE id = %s", (customer_id, cart["id"]))
            return cart["id"]
        try:
            return execute_query(
                "INSERT INTO carts (customer_id, session_token) VALUES (%s, %s)",
                (customer_id, session_token),
            )
        except Exception:
            # Handle race condition if another request created the cart simultaneously
            cart = query_one("SELECT id FROM carts WHERE session_token = %s", (session_token,))
            if cart:
                return cart["id"]
            raise

    @staticmethod
    def get_cart_items(session_token):
        cart = query_one("SELECT id FROM carts WHERE session_token = %s", (session_token,))
        if not cart:
            return []
        items = query_all(
            """SELECT ci.id AS cart_item_id, ci.product_id, ci.quantity,
                      p.name, p.price, p.stock_quantity, p.image_url
               FROM cart_items ci
               JOIN products p ON ci.product_id = p.id
               WHERE ci.cart_id = %s
               ORDER BY ci.added_at ASC""",
            (cart["id"],),
        )
        for item in items:
            item["subtotal"] = round(float(item["price"]) * int(item["quantity"]), 2)
        return items

    @staticmethod
    def get_cart_count(session_token):
        cart = query_one("SELECT id FROM carts WHERE session_token = %s", (session_token,))
        if not cart:
            return 0
        row = query_one("SELECT COALESCE(SUM(quantity), 0) AS total_qty FROM cart_items WHERE cart_id = %s", (cart["id"],))
        return int(row["total_qty"]) if row else 0

    @staticmethod
    def add_to_cart(session_token, product_id, quantity, customer_id=None):
        try:
            product_id = int(product_id)
            quantity = int(quantity)
        except (TypeError, ValueError):
            return False, "Invalid product or quantity."
        product = StoreModel.get_product_by_id(product_id)
        if not product:
            return False, "Product not found."
        if product["stock_quantity"] <= 0:
            return False, "This product is currently out of stock."
        if quantity < 1:
            return False, "Quantity must be at least 1."

        cart_id = StoreModel.get_or_create_cart(session_token, customer_id)
        existing = query_one(
            "SELECT id, quantity FROM cart_items WHERE cart_id = %s AND product_id = %s",
            (cart_id, product_id),
        )
        new_qty = (existing["quantity"] if existing else 0) + quantity
        if new_qty > product["stock_quantity"]:
            return False, f"Only {product['stock_quantity']} units available in stock."

        if existing:
            execute_query("UPDATE cart_items SET quantity = %s WHERE id = %s", (new_qty, existing["id"]))
        else:
            execute_query(
                "INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (%s, %s, %s)",
                (cart_id, product_id, quantity),
            )
        return True, f"Added {product['name']} to your cart."

    @staticmethod
    def update_cart_item(session_token, product_id, quantity):
        try:
            product_id = int(product_id)
            quantity = int(quantity)
        except (TypeError, ValueError):
            return False, "Invalid product or quantity.", 0
        product = StoreModel.get_product_by_id(product_id)
        if not product:
            return False, "Product not found.", 0
        if quantity < 1:
            return False, "Quantity must be at least 1.", 0
        if quantity > product["stock_quantity"]:
            return False, f"Only {product['stock_quantity']} units available in stock.", 0

        cart = query_one("SELECT id FROM carts WHERE session_token = %s", (session_token,))
        if not cart:
            return False, "Cart not found.", 0

        execute_query(
            "UPDATE cart_items SET quantity = %s WHERE cart_id = %s AND product_id = %s",
            (quantity, cart["id"], product_id),
        )
        return True, "Cart updated.", round(float(product["price"]) * quantity, 2)

    @staticmethod
    def remove_cart_item(session_token, product_id):
        cart = query_one("SELECT id FROM carts WHERE session_token = %s", (session_token,))
        if not cart:
            return
        execute_query("DELETE FROM cart_items WHERE cart_id = %s AND product_id = %s", (cart["id"], product_id))

    @staticmethod
    def clear_cart(session_token):
        cart = query_one("SELECT id FROM carts WHERE session_token = %s", (session_token,))
        if cart:
            execute_query("DELETE FROM cart_items WHERE cart_id = %s", (cart["id"],))

    # ------------------------------------------------------------------
    # Store Payment Settings
    # ------------------------------------------------------------------
    @staticmethod
    def get_store_settings():
        row = query_one("SELECT * FROM store_settings WHERE id = %s", (1,))
        if not row:
            return {
                "id": 1,
                "upi_enabled": 0,
                "upi_id": "",
                "upi_payee_name": "CLAY CART",
                "cod_enabled": 1,
                "currency": "INR",
                "shipping_minor": 0,
                "tax_rate_bps": 0,
            }
        return row

    @staticmethod
    def update_store_settings(upi_enabled, upi_id, upi_payee_name, cod_enabled, currency, shipping_minor=0, tax_rate_bps=0):
        upi_id = (upi_id or "").strip()
        upi_payee_name = (upi_payee_name or "").strip()
        currency = (currency or "INR").strip().upper()

        if upi_enabled:
            if currency != "INR":
                return False, "UPI QR can only be enabled when store currency is INR."
            if not is_valid_upi_id(upi_id):
                return False, "Enter a valid Merchant UPI ID (e.g. storename@okaxis or merchant@ybl)."
            if not upi_payee_name:
                return False, "Merchant / Payee display name is required when UPI is enabled."
        elif upi_id and not is_valid_upi_id(upi_id):
            return False, "Merchant UPI ID format is invalid (e.g. storename@okaxis)."

        try:
            shipping_minor = max(0, int(shipping_minor or 0))
            tax_rate_bps = max(0, min(5000, int(tax_rate_bps or 0)))
        except (TypeError, ValueError):
            return False, "Shipping and tax settings must be valid integers."

        existing = query_one("SELECT id FROM store_settings WHERE id = %s", (1,))
        if existing:
            execute_query(
                """UPDATE store_settings
                   SET upi_enabled = %s, upi_id = %s, upi_payee_name = %s,
                       cod_enabled = %s, currency = %s, shipping_minor = %s, tax_rate_bps = %s
                   WHERE id = %s""",
                (1 if upi_enabled else 0, upi_id, upi_payee_name, 1 if cod_enabled else 0, currency, shipping_minor, tax_rate_bps, 1),
            )
        else:
            execute_query(
                """INSERT INTO store_settings
                   (id, upi_enabled, upi_id, upi_payee_name, cod_enabled, currency, shipping_minor, tax_rate_bps)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (1, 1 if upi_enabled else 0, upi_id, upi_payee_name, 1 if cod_enabled else 0, currency, shipping_minor, tax_rate_bps),
            )
        return True, "Store payment settings saved."

    # ------------------------------------------------------------------
    # Orders & Checkout (Atomic Stock Deduction + Integer Paise Billing)
    # ------------------------------------------------------------------
    @staticmethod
    def _log_order_event(order_id, event_type, message):
        execute_query(
            "INSERT INTO order_events (order_id, event_type, message) VALUES (%s, %s, %s)",
            (order_id, event_type, message),
        )

    @staticmethod
    def place_order(session_token, customer_id, shipping_data, payment_method, discount_minor=0):
        settings = StoreModel.get_store_settings()
        if payment_method == "upi_qr":
            upi_ok, upi_err = is_upi_ready(settings)
            if not upi_ok:
                return None, upi_err or "UPI payment is currently unavailable."
        elif payment_method == "cod":
            if not bool(settings.get("cod_enabled")):
                return None, "Cash on Delivery is currently disabled."
        else:
            return None, "Invalid payment method selected."

        engine = get_db_engine()
        conn = get_connection()
        try:
            if engine == "sqlite":
                conn.execute("BEGIN IMMEDIATE")

            def _exec(sql, params=()):
                adapted = sql.replace("%s", "?") if engine == "sqlite" else sql
                if engine == "mysql":
                    with conn.cursor() as cur:
                        cur.execute(adapted, params)
                        return cur.lastrowid, cur.rowcount
                else:
                    cur = conn.execute(adapted, params)
                    return cur.lastrowid, cur.rowcount

            def _fetchall(sql, params=()):
                adapted = sql.replace("%s", "?") if engine == "sqlite" else sql
                if engine == "mysql":
                    with conn.cursor() as cur:
                        cur.execute(adapted, params)
                        return list(cur.fetchall())
                else:
                    cur = conn.execute(adapted, params)
                    return [dict(row) for row in cur.fetchall()]

            # Validate customer inside transaction so stale sessions can never cause FK errors.
            resolved_customer_id = None
            if customer_id is not None:
                c_rows = _fetchall("SELECT id FROM customers WHERE id = %s", (customer_id,))
                if c_rows:
                    resolved_customer_id = c_rows[0]["id"]

            # Load cart & live product rows inside transaction.
            cart_rows = _fetchall("SELECT id FROM carts WHERE session_token = %s", (session_token,))
            if not cart_rows:
                conn.rollback()
                return None, "Your cart is empty. Please add pottery items before placing an order."
            cart_id = cart_rows[0]["id"]

            lock_suffix = " FOR UPDATE" if engine == "mysql" else ""
            items = _fetchall(
                f"""SELECT ci.product_id, ci.quantity,
                           p.name, p.price, p.stock_quantity
                    FROM cart_items ci
                    JOIN products p ON ci.product_id = p.id
                    WHERE ci.cart_id = %s
                    ORDER BY ci.added_at ASC{lock_suffix}""",
                (cart_id,),
            )
            if not items:
                conn.rollback()
                return None, "Your cart is empty. Please add pottery items before placing an order."

            # Verify sufficient stock for every item before creating the order.
            for item in items:
                qty = int(item["quantity"])
                avail = int(item["stock_quantity"])
                if qty < 1:
                    conn.rollback()
                    return None, f"Invalid quantity for '{item['name']}'."
                if avail < qty:
                    conn.rollback()
                    return None, f"Insufficient stock for '{item['name']}'. Only {avail} left."

            totals = calculate_cart_totals(items, settings, discount_minor=discount_minor)
            grand_total_minor = totals["grand_total_minor"]
            total_amount = round(grand_total_minor / 100.0, 2)
            currency = (settings.get("currency") or "INR").upper()

            if payment_method == "upi_qr":
                payment_status = "pending"
                remaining_amount_minor = 0
                method_desc = "UPI"
            else:
                payment_status = "cod_pending"
                remaining_amount_minor = grand_total_minor
                method_desc = "Cash on Delivery"

            order_id, _ = _exec(
                """INSERT INTO orders
                   (customer_id, total_amount, subtotal_minor, discount_minor, shipping_minor,
                    tax_minor, grand_total_minor, currency, order_status, payment_method,
                    payment_status, advance_amount_minor, remaining_amount_minor, advance_paid)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (
                    resolved_customer_id,
                    total_amount,
                    totals["subtotal_minor"],
                    totals["discount_minor"],
                    totals["shipping_minor"],
                    totals["tax_minor"],
                    grand_total_minor,
                    currency,
                    "order_placed",
                    payment_method,
                    payment_status,
                    0,
                    remaining_amount_minor,
                    0,
                ),
            )

            order_number = f"CC-{order_id:05d}"
            tx_ref = f"TXN-{order_number}-{secrets.token_hex(2).upper()}"
            _exec(
                "UPDATE orders SET order_number = %s, transaction_ref = %s WHERE id = %s",
                (order_number, tx_ref, order_id),
            )

            _exec(
                """INSERT INTO shipping_details (order_id, customer_name, phone, address, city, state, pincode)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    order_id,
                    shipping_data["customer_name"].strip(),
                    shipping_data["phone"].strip(),
                    shipping_data["address"].strip(),
                    shipping_data["city"].strip(),
                    shipping_data["state"].strip(),
                    shipping_data["pincode"].strip(),
                ),
            )

            for item in items:
                qty = int(item["quantity"])
                unit_minor = int(round(float(item["price"]) * 100))
                _exec(
                    """INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, unit_price_minor)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (order_id, item["product_id"], item["name"], qty, float(item["price"]), unit_minor),
                )
                _, updated_rows = _exec(
                    "UPDATE products SET stock_quantity = stock_quantity - %s WHERE id = %s AND stock_quantity >= %s",
                    (qty, item["product_id"], qty),
                )
                if updated_rows != 1:
                    conn.rollback()
                    return None, f"Insufficient stock for '{item['name']}'. Please update your cart and try again."

                inv_rows = _fetchall(
                    "SELECT id FROM inventory WHERE product_id = %s",
                    (item["product_id"],),
                )
                if inv_rows:
                    _exec(
                        "UPDATE inventory SET available_stock = (SELECT stock_quantity FROM products WHERE id = %s) WHERE product_id = %s",
                        (item["product_id"], item["product_id"]),
                    )
                else:
                    _exec(
                        "INSERT INTO inventory (product_id, available_stock, low_stock_threshold) SELECT id, stock_quantity, 5 FROM products WHERE id = %s",
                        (item["product_id"],),
                    )

            _exec(
                "INSERT INTO order_events (order_id, event_type, message) VALUES (%s, %s, %s)",
                (
                    order_id,
                    "order_placed",
                    f"Order {order_number} placed via {method_desc}.",
                ),
            )

            # Clear cart atomically inside the same transaction.
            _exec("DELETE FROM cart_items WHERE cart_id = %s", (cart_id,))

            conn.commit()
            return order_id, None
        except Exception:
            conn.rollback()
            logger.exception("Order placement failed for session_token=%s", session_token)
            return None, "We could not process your order right now. No items were charged and your cart is safe. Please try again."
        finally:
            conn.close()

    @staticmethod
    def submit_customer_utr(order_id, utr):
        utr_clean = (utr or "").strip()
        if len(utr_clean) < 6:
            return False, "Please enter a valid UTR / Transaction Reference (at least 6 characters)."

        order = query_one("SELECT id, order_number, payment_status, order_status FROM orders WHERE id = %s", (order_id,))
        if not order:
            return False, "Order not found."
        if order["order_status"] in ("cancelled", "Cancelled"):
            return False, "Cannot submit payment for a cancelled order."
        if order["payment_status"] in ("paid", "Paid", "refunded", "Refunded"):
            return False, "Payment for this order is already finalized."

        execute_query(
            "UPDATE orders SET customer_utr = %s, payment_status = %s WHERE id = %s",
            (utr_clean, "verification_pending", order_id),
        )
        order_number = order.get("order_number") or f"CC-{order_id:05d}"
        StoreModel._log_order_event(
            order_id,
            "utr_submitted",
            f"Customer submitted UTR '{utr_clean}' for {order_number}. Awaiting admin verification.",
        )
        return True, "UTR submitted! Your payment is now pending admin verification."

    @staticmethod
    def cancel_customer_order(order_id, customer_id):
        """Cancel only a customer's newly placed order and restore its inventory atomically."""
        engine = get_db_engine()
        conn = get_connection()
        try:
            if engine == "sqlite":
                conn.execute("BEGIN IMMEDIATE")
            def run(sql, params=()):
                adapted = sql.replace("%s", "?") if engine == "sqlite" else sql
                if engine == "mysql":
                    with conn.cursor() as cur:
                        cur.execute(adapted, params)
                        return cur.fetchall() if cur.description else None
                cur = conn.execute(adapted, params)
                return cur.fetchall() if cur.description else None

            lock_suffix = " FOR UPDATE" if engine == "mysql" else ""
            rows = run("SELECT id, order_status FROM orders WHERE id = %s AND customer_id = %s" + lock_suffix, (order_id, customer_id))
            if not rows:
                conn.rollback()
                return False, "Order not found."
            order = rows[0]
            status = order["order_status"] if isinstance(order, dict) else order[1]
            if status not in ("order_placed", "Pending"):
                conn.rollback()
                return False, "Only newly placed orders can be cancelled. Please contact the store if you need help."

            item_rows = run("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,)) or []
            for item in item_rows:
                product_id = item["product_id"] if isinstance(item, dict) else item[0]
                quantity = item["quantity"] if isinstance(item, dict) else item[1]
                run("UPDATE products SET stock_quantity = stock_quantity + %s WHERE id = %s", (quantity, product_id))
                run("UPDATE inventory SET available_stock = available_stock + %s WHERE product_id = %s", (quantity, product_id))
            run("UPDATE orders SET order_status = %s WHERE id = %s AND customer_id = %s", ("cancelled", order_id, customer_id))
            run(
                "INSERT INTO order_events (order_id, event_type, message) VALUES (%s, %s, %s)",
                (order_id, "order_cancelled", "Order cancelled by customer; stock restored."),
            )
            conn.commit()
            return True, "Your order has been cancelled and the stock has been restored."
        except Exception as exc:
            conn.rollback()
            return False, f"Unable to cancel order: {exc}"
        finally:
            conn.close()

    @staticmethod
    def get_order_details(order_id):
        order = query_one(
            """SELECT o.*,
                      COALESCE(s.customer_name, 'Customer') AS customer_name,
                      COALESCE(s.phone, '') AS phone,
                      COALESCE(s.address, '') AS address,
                      COALESCE(s.city, '') AS city,
                      COALESCE(s.state, '') AS state,
                      COALESCE(s.pincode, '') AS pincode
               FROM orders o
               LEFT JOIN shipping_details s ON s.order_id = o.id
               WHERE o.id = %s""",
            (order_id,),
        )
        if not order:
            return None, []
        items = query_all("SELECT * FROM order_items WHERE order_id = %s", (order_id,))
        order["events"] = query_all(
            "SELECT * FROM order_events WHERE order_id = %s ORDER BY id ASC",
            (order_id,),
        )
        return order, items

    @staticmethod
    def get_customer_orders(customer_id):
        orders = query_all(
            """SELECT o.*,
                      COALESCE(s.customer_name, 'Customer') AS customer_name,
                      COALESCE(s.city, '') AS city,
                      COALESCE(s.state, '') AS state,
                      COALESCE(s.pincode, '') AS pincode
               FROM orders o
               LEFT JOIN shipping_details s ON s.order_id = o.id
               WHERE o.customer_id = %s
               ORDER BY o.id DESC""",
            (customer_id,),
        )
        for order in orders:
            order["items"] = query_all(
                "SELECT product_name, quantity, unit_price, unit_price_minor FROM order_items WHERE order_id = %s",
                (order["id"],),
            )
        return orders

    # ------------------------------------------------------------------
    # Wishlist and contact inquiries
    # ------------------------------------------------------------------
    @staticmethod
    def get_customer_wishlist(customer_id):
        return query_all(
            """SELECT p.*, c.name AS category_name FROM wishlists w
               JOIN products p ON p.id = w.product_id
               JOIN categories c ON c.id = p.category_id
               WHERE w.customer_id = %s ORDER BY w.id DESC""",
            (customer_id,),
        )

    @staticmethod
    def toggle_wishlist(customer_id, product_id):
        if not query_one("SELECT id FROM products WHERE id = %s", (product_id,)):
            return False, "Product not found.", False
        existing = query_one(
            "SELECT id FROM wishlists WHERE customer_id = %s AND product_id = %s",
            (customer_id, product_id),
        )
        if existing:
            execute_query("DELETE FROM wishlists WHERE id = %s", (existing["id"],))
            return True, "Removed from your wishlist.", False
        execute_query(
            "INSERT INTO wishlists (customer_id, product_id) VALUES (%s, %s)",
            (customer_id, product_id),
        )
        return True, "Added to your wishlist.", True

    @staticmethod
    def create_contact_message(name, email, phone, topic, message):
        return execute_query(
            """INSERT INTO contact_messages (name, email, phone, topic, message)
               VALUES (%s, %s, %s, %s, %s)""",
            (name, email, phone or None, topic, message),
        )

    @staticmethod
    def get_contact_messages():
        return query_all("SELECT * FROM contact_messages ORDER BY id DESC")

    @staticmethod
    def update_contact_message_status(message_id, status):
        if status not in {"New", "Read", "Resolved"}:
            return False, "Invalid message status."
        if not query_one("SELECT id FROM contact_messages WHERE id = %s", (message_id,)):
            return False, "Message not found."
        execute_query("UPDATE contact_messages SET status = %s WHERE id = %s", (status, message_id))
        return True, "Message status updated."

    @staticmethod
    def delete_contact_message(message_id):
        execute_query("DELETE FROM contact_messages WHERE id = %s", (message_id,))

    # ------------------------------------------------------------------
    # Customer Product Reviews
    # ------------------------------------------------------------------
    @staticmethod
    def get_product_reviews(product_id):
        return query_all(
            """SELECT r.id, r.rating, r.review_text, r.created_at, c.full_name
               FROM product_reviews r
               JOIN customers c ON c.id = r.customer_id
               WHERE r.product_id = %s AND r.status = %s
               ORDER BY r.created_at DESC, r.id DESC""",
            (product_id, "approved"),
        )

    @staticmethod
    def get_reviewable_orders(customer_id, product_id):
        return query_all(
            """SELECT DISTINCT o.id, o.order_number, o.created_at
               FROM orders o
               JOIN order_items oi ON oi.order_id = o.id
               LEFT JOIN product_reviews r
                 ON r.order_id = o.id AND r.product_id = oi.product_id
               WHERE o.customer_id = %s
                 AND oi.product_id = %s
                 AND LOWER(o.order_status) = %s
                 AND r.id IS NULL
               ORDER BY o.id DESC""",
            (customer_id, product_id, "delivered"),
        )

    @staticmethod
    def create_product_review(customer_id, order_id, product_id, rating, review_text):
        if rating not in range(1, 6):
            return False, "Please select a rating from 1 to 5 stars."
        review_text = (review_text or "").strip()
        if len(review_text) < 5:
            return False, "Please write at least 5 characters in your review."
        if len(review_text) > 2000:
            return False, "Your review must be 2,000 characters or fewer."

        eligible = query_one(
            """SELECT o.id
               FROM orders o
               JOIN order_items oi ON oi.order_id = o.id
               WHERE o.id = %s AND o.customer_id = %s
                 AND oi.product_id = %s AND LOWER(o.order_status) = %s""",
            (order_id, customer_id, product_id, "delivered"),
        )
        if not eligible:
            return False, "You can review this product only after your order is delivered."

        already_reviewed = query_one(
            "SELECT id FROM product_reviews WHERE order_id = %s AND product_id = %s",
            (order_id, product_id),
        )
        if already_reviewed:
            return False, "You have already submitted a review for this product in that order."

        try:
            execute_query(
                """INSERT INTO product_reviews
                   (customer_id, order_id, product_id, rating, review_text, status)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (customer_id, order_id, product_id, rating, review_text, "pending"),
            )
        except Exception:
            return False, "Your review could not be submitted. It may already have been submitted."
        return True, "Thank you! Your review was submitted and is waiting for admin approval."

    @staticmethod
    def get_all_reviews_admin():
        return query_all(
            """SELECT r.*, c.full_name, c.email, p.name AS product_name,
                      o.order_number
               FROM product_reviews r
               JOIN customers c ON c.id = r.customer_id
               JOIN products p ON p.id = r.product_id
               JOIN orders o ON o.id = r.order_id
               ORDER BY CASE WHEN r.status = 'pending' THEN 0 ELSE 1 END,
                        r.created_at DESC, r.id DESC"""
        )

    @staticmethod
    def update_review_status(review_id, status):
        if status not in {"approved", "rejected"}:
            return False, "Invalid review status."
        review = query_one("SELECT id FROM product_reviews WHERE id = %s", (review_id,))
        if not review:
            return False, "Review not found."
        execute_query("UPDATE product_reviews SET status = %s WHERE id = %s", (status, review_id))
        return True, f"Review {status}."

    # ------------------------------------------------------------------
    # Admin Dashboard, Payment Verification & Transport Gating
    # ------------------------------------------------------------------
    @staticmethod
    def get_admin_dashboard_data():
        total_products = query_one("SELECT COUNT(*) AS cnt FROM products")["cnt"]
        total_categories = query_one("SELECT COUNT(*) AS cnt FROM categories")["cnt"]
        total_orders = query_one("SELECT COUNT(*) AS cnt FROM orders")["cnt"]
        total_customers = query_one("SELECT COUNT(*) AS cnt FROM customers")["cnt"]
        pending_reviews = query_one("SELECT COUNT(*) AS cnt FROM product_reviews WHERE status = %s", ("pending",))["cnt"]
        paid_revenue = query_one(
            "SELECT COALESCE(SUM(grand_total_minor), 0) AS amount FROM orders WHERE payment_status = %s",
            ("paid",),
        )["amount"] or 0
        low_stock_products = query_all(
            "SELECT id, name, stock_quantity FROM products WHERE stock_quantity <= 5 ORDER BY stock_quantity ASC"
        )
        recent_orders = query_all(
            """SELECT o.id, o.order_number, o.total_amount, o.grand_total_minor,
                      o.order_status, o.payment_method, o.payment_status,
                      o.created_at, COALESCE(s.customer_name, 'Guest') AS customer_name
               FROM orders o
               LEFT JOIN shipping_details s ON s.order_id = o.id
               ORDER BY o.id DESC
               LIMIT 6"""
        )
        inventory_summary = query_all(
            """SELECT p.id, p.name, p.price, p.stock_quantity, c.name AS category_name
               FROM products p
               JOIN categories c ON p.category_id = c.id
               ORDER BY p.stock_quantity ASC, p.id ASC
               LIMIT 10"""
        )
        status_rows = query_all("SELECT order_status, COUNT(*) AS cnt FROM orders GROUP BY order_status")
        order_status_counts = {"Pending": 0, "Processing": 0, "Shipped": 0, "Delivered": 0, "Cancelled": 0}
        for r in status_rows:
            st = r["order_status"]
            if st in ("order_placed", "Pending"):
                order_status_counts["Pending"] += r["cnt"]
            elif st in ("order_confirmed", "in_production", "quality_check", "ready_to_ship", "Processing"):
                order_status_counts["Processing"] += r["cnt"]
            elif st in ("out_for_delivery", "Shipped"):
                order_status_counts["Shipped"] += r["cnt"]
            elif st in ("delivered", "Delivered"):
                order_status_counts["Delivered"] += r["cnt"]
            elif st in ("cancelled", "Cancelled"):
                order_status_counts["Cancelled"] += r["cnt"]

        return {
            "stats": {
                "total_products": total_products,
                "total_categories": total_categories,
                "total_orders": total_orders,
                "total_customers": total_customers,
                "pending_reviews": pending_reviews,
                "paid_revenue": round(int(paid_revenue) / 100, 2),
                "low_stock_count": len(low_stock_products),
            },
            "low_stock_products": low_stock_products,
            "recent_orders": recent_orders,
            "inventory_summary": inventory_summary,
            "order_status_counts": order_status_counts,
        }

    @staticmethod
    def get_all_orders_admin():
        orders = query_all(
            """SELECT o.*,
                      COALESCE(s.customer_name, 'Customer') AS customer_name,
                      COALESCE(s.phone, '') AS phone,
                      COALESCE(s.address, '') AS address,
                      COALESCE(s.city, '') AS city,
                      COALESCE(s.state, '') AS state,
                      COALESCE(s.pincode, '') AS pincode
               FROM orders o
               LEFT JOIN shipping_details s ON s.order_id = o.id
               ORDER BY o.id DESC"""
        )
        for order in orders:
            order["items"] = query_all("SELECT * FROM order_items WHERE order_id = %s", (order["id"],))
            order["events"] = query_all("SELECT * FROM order_events WHERE order_id = %s ORDER BY id DESC", (order["id"],))
        return orders

    @staticmethod
    def verify_upi_payment(order_id):
        order = query_one("SELECT * FROM orders WHERE id = %s", (order_id,))
        if not order:
            return False, "Order not found."
        if order["payment_method"] != "upi_qr":
            return False, "Order is not a UPI QR order."
        if not (order.get("customer_utr") or "").strip():
            return False, "Cannot verify UPI payment: customer has not submitted a UTR yet."
        execute_query("UPDATE orders SET payment_status = %s WHERE id = %s", ("paid", order_id))
        StoreModel._log_order_event(
            order_id,
            "upi_verified",
            f"Admin verified UPI payment (UTR: {order['customer_utr']}). Payment marked as paid; invoice unlocked.",
        )
        return True, "UPI payment verified and marked as paid."

    @staticmethod
    def reject_upi_payment(order_id):
        order = query_one("SELECT * FROM orders WHERE id = %s", (order_id,))
        if not order:
            return False, "Order not found."
        if order["payment_method"] != "upi_qr":
            return False, "Order is not a UPI QR order."
        execute_query("UPDATE orders SET payment_status = %s WHERE id = %s", ("failed", order_id))
        StoreModel._log_order_event(
            order_id,
            "upi_rejected",
            "Admin rejected UPI payment and marked it as failed.",
        )
        return True, "UPI payment marked as failed."

    @staticmethod
    def confirm_cod_collected(order_id):
        """Confirm the full COD amount was collected when the order was delivered."""
        order = query_one("SELECT * FROM orders WHERE id = %s", (order_id,))
        if not order:
            return False, "Order not found."
        if order["payment_method"] != "cod":
            return False, "Order is not a Cash on Delivery order."
        if order.get("order_status") != "delivered":
            return False, "Order must be marked 'Delivered' before confirming Cash on Delivery collection."
        execute_query("UPDATE orders SET payment_status = %s WHERE id = %s", ("paid", order_id))
        StoreModel._log_order_event(
            order_id,
            "cod_collected",
            "Cash on Delivery payment collected on delivery. Payment marked as paid; invoice unlocked.",
        )
        return True, "Cash on Delivery payment confirmed! Invoice is now unlocked."

    @staticmethod
    def confirm_refund(order_id):
        order = query_one("SELECT * FROM orders WHERE id = %s", (order_id,))
        if not order:
            return False, "Order not found."
        if order.get("payment_status") != "paid":
            return False, "Only paid orders can be refunded."
        execute_query("UPDATE orders SET payment_status = %s WHERE id = %s", ("refunded", order_id))
        StoreModel._log_order_event(
            order_id,
            "refund_confirmed",
            "Admin explicitly confirmed refund. Payment status set to refunded.",
        )
        return True, "Refund confirmed and payment status updated to refunded."

    @staticmethod
    def update_order_status(order_id, order_status, payment_status=None):
        if order_status not in ORDER_STATUSES:
            return False, "Invalid order status."

        engine = get_db_engine()
        conn = get_connection()
        try:
            if engine == "sqlite":
                conn.execute("BEGIN IMMEDIATE")
            def run(sql, params=()):
                adapted = sql.replace("%s", "?") if engine == "sqlite" else sql
                if engine == "mysql":
                    with conn.cursor() as cur:
                        cur.execute(adapted, params)
                        return cur.fetchall() if cur.description else None
                cur = conn.execute(adapted, params)
                return cur.fetchall() if cur.description else None

            lock = " FOR UPDATE" if engine == "mysql" else ""
            rows = run("SELECT * FROM orders WHERE id = %s" + lock, (order_id,))
            if not rows:
                conn.rollback()
                return False, "Order not found."
            order = dict(rows[0])

            ok, gate_err = can_advance_to_status(order, order_status)
            if not ok:
                conn.rollback()
                return False, gate_err

            previous = order["order_status"]
            if previous not in ("cancelled", "Cancelled") and order_status == "cancelled":
                items = run("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,)) or []
                for item in items:
                    pid = item["product_id"] if isinstance(item, dict) else item[0]
                    qty = item["quantity"] if isinstance(item, dict) else item[1]
                    run("UPDATE products SET stock_quantity = stock_quantity + %s WHERE id = %s", (qty, pid))
                    run("UPDATE inventory SET available_stock = available_stock + %s WHERE product_id = %s", (qty, pid))

            label = ORDER_STATUS_LABELS.get(order_status, order_status)
            prev_label = ORDER_STATUS_LABELS.get(previous, previous)
            run("UPDATE orders SET order_status = %s WHERE id = %s", (order_status, order_id))
            run(
                "INSERT INTO order_events (order_id, event_type, message) VALUES (%s, %s, %s)",
                (order_id, "status_updated", f"Order status updated from '{prev_label}' to '{label}'."),
            )
            conn.commit()
            return True, f"Order status updated to {label}."
        except Exception:
            conn.rollback()
            logger.exception("Failed to update order_id=%s status=%s", order_id, order_status)
            return False, "Unable to update order status right now. Please try again."
        finally:
            conn.close()
