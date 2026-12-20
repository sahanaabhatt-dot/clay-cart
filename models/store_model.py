from werkzeug.security import generate_password_hash, check_password_hash
from database.db import query_all, query_one, execute_query, get_connection, get_db_engine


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
    def update_category(category_id, name, description):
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
        if len(new_password) < 8:
            return False, "New password must be at least 8 characters long."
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
        cart = query_one("SELECT * FROM carts WHERE session_token = %s", (session_token,))
        if cart:
            if customer_id and not cart["customer_id"]:
                execute_query("UPDATE carts SET customer_id = %s WHERE id = %s", (customer_id, cart["id"]))
            return cart["id"]
        return execute_query(
            "INSERT INTO carts (customer_id, session_token) VALUES (%s, %s)",
            (customer_id, session_token),
        )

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
    # Orders & Checkout (Atomic Stock Deduction)
    # ------------------------------------------------------------------
    @staticmethod
    def place_order(session_token, customer_id, shipping_data, payment_method):
        items = StoreModel.get_cart_items(session_token)
        if not items:
            return None, "Your cart is empty. Please add pottery items before placing an order."

        # Verify stock before committing
        for item in items:
            fresh_prod = StoreModel.get_product_by_id(item["product_id"])
            if not fresh_prod or fresh_prod["stock_quantity"] < item["quantity"]:
                avail = fresh_prod["stock_quantity"] if fresh_prod else 0
                return None, f"Insufficient stock for '{item['name']}'. Only {avail} left."

        total_amount = round(sum(float(i["price"]) * int(i["quantity"]) for i in items), 2)
        payment_status = "Pending" if payment_method == "Cash on Delivery" else "Demo Only"

        engine = get_db_engine()
        conn = get_connection()
        try:
            def _exec(sql, params):
                adapted = sql.replace("%s", "?") if engine == "sqlite" else sql
                if engine == "mysql":
                    with conn.cursor() as cur:
                        cur.execute(adapted, params)
                        return cur.lastrowid
                else:
                    cur = conn.execute(adapted, params)
                    return cur.lastrowid

            order_id = _exec(
                """INSERT INTO orders (customer_id, total_amount, order_status, payment_method, payment_status)
                   VALUES (%s, %s, %s, %s, %s)""",
                (customer_id, total_amount, "Pending", payment_method, payment_status),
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
                _exec(
                    """INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (order_id, item["product_id"], item["name"], item["quantity"], float(item["price"])),
                )
                # Deduct stock safely preventing negative inventory
                _exec(
                    "UPDATE products SET stock_quantity = stock_quantity - %s WHERE id = %s AND stock_quantity >= %s",
                    (item["quantity"], item["product_id"], item["quantity"]),
                )
                _exec(
                    "UPDATE inventory SET available_stock = available_stock - %s WHERE product_id = %s AND available_stock >= %s",
                    (item["quantity"], item["product_id"], item["quantity"]),
                )

            conn.commit()
        except Exception as exc:
            conn.rollback()
            return None, f"Unable to process order: {exc}"
        finally:
            conn.close()

        StoreModel.clear_cart(session_token)
        return order_id, None

    @staticmethod
    def cancel_customer_order(order_id, customer_id):
        """Cancel only a customer's pending order and restore its inventory atomically."""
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
            if status != "Pending":
                conn.rollback()
                return False, "Only pending orders can be cancelled. Please contact the store if you need help."

            item_rows = run("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,)) or []
            for item in item_rows:
                product_id = item["product_id"] if isinstance(item, dict) else item[0]
                quantity = item["quantity"] if isinstance(item, dict) else item[1]
                run("UPDATE products SET stock_quantity = stock_quantity + %s WHERE id = %s", (quantity, product_id))
                run("UPDATE inventory SET available_stock = available_stock + %s WHERE product_id = %s", (quantity, product_id))
            run("UPDATE orders SET order_status = %s WHERE id = %s AND customer_id = %s", ("Cancelled", order_id, customer_id))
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
            """SELECT o.*, s.customer_name, s.phone, s.address, s.city, s.state, s.pincode
               FROM orders o
               JOIN shipping_details s ON s.order_id = o.id
               WHERE o.id = %s""",
            (order_id,),
        )
        if not order:
            return None, []
        items = query_all("SELECT * FROM order_items WHERE order_id = %s", (order_id,))
        return order, items

    @staticmethod
    def get_customer_orders(customer_id):
        orders = query_all(
            """SELECT o.*, s.customer_name, s.city, s.state, s.pincode
               FROM orders o
               JOIN shipping_details s ON s.order_id = o.id
               WHERE o.customer_id = %s
               ORDER BY o.id DESC""",
            (customer_id,),
        )
        # Attach order items to each order
        for order in orders:
            order["items"] = query_all(
                "SELECT product_name, quantity, unit_price FROM order_items WHERE order_id = %s",
                (order["id"],),
            )
        return orders

    # ------------------------------------------------------------------
    # Admin Dashboard & Order Management
    # ------------------------------------------------------------------
    @staticmethod
    def get_admin_dashboard_data():
        total_products = query_one("SELECT COUNT(*) AS cnt FROM products")["cnt"]
        total_categories = query_one("SELECT COUNT(*) AS cnt FROM categories")["cnt"]
        total_orders = query_one("SELECT COUNT(*) AS cnt FROM orders")["cnt"]
        low_stock_products = query_all(
            "SELECT id, name, stock_quantity FROM products WHERE stock_quantity <= 5 ORDER BY stock_quantity ASC"
        )
        recent_orders = query_all(
            """SELECT o.id, o.total_amount, o.order_status, o.created_at, s.customer_name
               FROM orders o
               JOIN shipping_details s ON s.order_id = o.id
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
        order_status_counts = {"Pending": 0, "Processing": 0, "Shipped": 0, "Delivered": 0}
        for r in status_rows:
            order_status_counts[r["order_status"]] = r["cnt"]

        return {
            "stats": {
                "total_products": total_products,
                "total_categories": total_categories,
                "total_orders": total_orders,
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
            """SELECT o.*, s.customer_name, s.phone, s.city, s.state, s.pincode
               FROM orders o
               JOIN shipping_details s ON s.order_id = o.id
               ORDER BY o.id DESC"""
        )
        for order in orders:
            order["items"] = query_all("SELECT * FROM order_items WHERE order_id = %s", (order["id"],))
        return orders

    @staticmethod
    def update_order_status(order_id, order_status, payment_status):
        allowed_statuses = {"Pending", "Processing", "Shipped", "Delivered", "Cancelled"}
        allowed_payments = {"Pending", "Paid", "Failed", "Refunded", "Demo Only"}
        if order_status not in allowed_statuses or payment_status not in allowed_payments:
            return False, "Invalid order or payment status."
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
            rows = run("SELECT order_status FROM orders WHERE id = %s" + lock, (order_id,))
            if not rows:
                conn.rollback()
                return False, "Order not found."
            previous = rows[0]["order_status"] if isinstance(rows[0], dict) else rows[0][0]
            if previous == "Cancelled" and order_status != "Cancelled":
                conn.rollback()
                return False, "A cancelled order cannot be reopened. Create a new order instead."
            if previous != "Cancelled" and order_status == "Cancelled":
                items = run("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,)) or []
                for item in items:
                    pid = item["product_id"] if isinstance(item, dict) else item[0]
                    qty = item["quantity"] if isinstance(item, dict) else item[1]
                    run("UPDATE products SET stock_quantity = stock_quantity + %s WHERE id = %s", (qty, pid))
                    run("UPDATE inventory SET available_stock = available_stock + %s WHERE product_id = %s", (qty, pid))
            run("UPDATE orders SET order_status = %s, payment_status = %s WHERE id = %s", (order_status, payment_status, order_id))
            conn.commit()
            return True, "Order status updated successfully."
        except Exception as exc:
            conn.rollback()
            return False, f"Unable to update order: {exc}"
        finally:
            conn.close()
