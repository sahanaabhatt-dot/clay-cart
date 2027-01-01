import os
import sqlite3
try:
    import pymysql
    from pymysql.cursors import DictCursor
except ImportError:
    pymysql = None
    DictCursor = None
from werkzeug.security import generate_password_hash
from config import Config
from database.seed_products import CATEGORIES, CATEGORY_CATALOGUE

_ACTIVE_ENGINE = None


def _try_mysql_connection():
    conn = pymysql.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DATABASE,
        cursorclass=DictCursor,
        autocommit=False,
        connect_timeout=3,
    )
    return conn


def get_db_engine():
    global _ACTIVE_ENGINE
    if _ACTIVE_ENGINE is not None:
        return _ACTIVE_ENGINE

    if Config.DB_ENGINE == "mysql":
        try:
            conn = _try_mysql_connection()
            conn.close()
            _ACTIVE_ENGINE = "mysql"
            return _ACTIVE_ENGINE
        except Exception:
            # Try creating database on MySQL first
            try:
                root_conn = pymysql.connect(
                    host=Config.MYSQL_HOST,
                    port=Config.MYSQL_PORT,
                    user=Config.MYSQL_USER,
                    password=Config.MYSQL_PASSWORD,
                    cursorclass=DictCursor,
                    connect_timeout=3,
                )
                with root_conn.cursor() as cur:
                    cur.execute(
                        f"CREATE DATABASE IF NOT EXISTS `{Config.MYSQL_DATABASE}` "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                    )
                root_conn.commit()
                root_conn.close()
                _ACTIVE_ENGINE = "mysql"
                return _ACTIVE_ENGINE
            except Exception:
                _ACTIVE_ENGINE = "sqlite"
                return _ACTIVE_ENGINE
    _ACTIVE_ENGINE = "sqlite"
    return _ACTIVE_ENGINE


def get_connection():
    engine = get_db_engine()
    if engine == "mysql":
        return _try_mysql_connection()
    os.makedirs(os.path.dirname(Config.SQLITE_PATH), exist_ok=True)
    conn = sqlite3.connect(Config.SQLITE_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 15000")
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.Error:
        pass
    return conn


def _adapt_sql(sql, engine):
    if engine == "sqlite":
        return sql.replace("%s", "?")
    return sql


def query_all(sql, params=()):
    engine = get_db_engine()
    conn = get_connection()
    try:
        adapted = _adapt_sql(sql, engine)
        if engine == "mysql":
            with conn.cursor() as cur:
                cur.execute(adapted, params)
                return list(cur.fetchall())
        else:
            cur = conn.execute(adapted, params)
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def query_one(sql, params=()):
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute_query(sql, params=()):
    engine = get_db_engine()
    conn = get_connection()
    try:
        adapted = _adapt_sql(sql, engine)
        if engine == "mysql":
            with conn.cursor() as cur:
                cur.execute(adapted, params)
                last_id = cur.lastrowid
            conn.commit()
            return last_id
        else:
            cur = conn.execute(adapted, params)
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()


def init_database():
    """Initialize tables in MySQL (or SQLite fallback) and seed sample Indian pottery data."""
    engine = get_db_engine()
    conn = get_connection()

    sqlite_ddl = [
        """CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS administrators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL,
            image_file TEXT DEFAULT 'prod-clay-handi.jpg',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            clay_type TEXT DEFAULT 'Natural Red Terracotta',
            price REAL NOT NULL,
            stock_quantity INTEGER NOT NULL DEFAULT 0,
            image_url TEXT NOT NULL DEFAULT 'prod-clay-handi.jpg',
            is_featured INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
        )""",
        """CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL UNIQUE,
            available_stock INTEGER NOT NULL DEFAULT 0,
            low_stock_threshold INTEGER NOT NULL DEFAULT 5,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        )""",
        """CREATE TABLE IF NOT EXISTS carts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NULL,
            session_token TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
        )""",
        """CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cart_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(cart_id, product_id),
            FOREIGN KEY (cart_id) REFERENCES carts(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        )""",
        """CREATE TABLE IF NOT EXISTS customer_addresses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            label TEXT NOT NULL DEFAULT 'Home',
            recipient TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            pincode TEXT NOT NULL,
            is_default INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
        )""",
        """CREATE TABLE IF NOT EXISTS store_settings (
            id INTEGER PRIMARY KEY,
            upi_enabled INTEGER NOT NULL DEFAULT 0,
            upi_id TEXT NOT NULL DEFAULT '',
            upi_payee_name TEXT NOT NULL DEFAULT 'CLAY CART',
            cod_enabled INTEGER NOT NULL DEFAULT 1,
            currency TEXT NOT NULL DEFAULT 'INR',
            shipping_minor INTEGER NOT NULL DEFAULT 0,
            tax_rate_bps INTEGER NOT NULL DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT NULL UNIQUE,
            customer_id INTEGER NULL,
            total_amount REAL NOT NULL,
            subtotal_minor INTEGER NOT NULL DEFAULT 0,
            discount_minor INTEGER NOT NULL DEFAULT 0,
            shipping_minor INTEGER NOT NULL DEFAULT 0,
            tax_minor INTEGER NOT NULL DEFAULT 0,
            grand_total_minor INTEGER NOT NULL DEFAULT 0,
            currency TEXT NOT NULL DEFAULT 'INR',
            order_status TEXT NOT NULL DEFAULT 'order_placed',
            payment_method TEXT NOT NULL,
            payment_status TEXT NOT NULL DEFAULT 'pending',
            advance_amount_minor INTEGER NOT NULL DEFAULT 0,
            remaining_amount_minor INTEGER NOT NULL DEFAULT 0,
            advance_paid INTEGER NOT NULL DEFAULT 0,
            customer_utr TEXT NULL,
            transaction_ref TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
        )""",
        """CREATE TABLE IF NOT EXISTS order_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
        )""",
        """CREATE TABLE IF NOT EXISTS shipping_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL UNIQUE,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            pincode TEXT NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
        )""",
        """CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            unit_price_minor INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
        )"""
    ]

    try:
        if engine == "mysql":
            schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
            with open(schema_path, "r", encoding="utf-8") as f:
                raw_sql = f.read()
            statements = [s.strip() for s in raw_sql.split(";") if s.strip() and not s.strip().upper().startswith("CREATE DATABASE") and not s.strip().upper().startswith("USE ")]
            statements.append("""CREATE TABLE IF NOT EXISTS customer_addresses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                customer_id INT NOT NULL,
                label VARCHAR(40) NOT NULL DEFAULT 'Home',
                recipient VARCHAR(120) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                address TEXT NOT NULL,
                city VARCHAR(80) NOT NULL,
                state VARCHAR(80) NOT NULL,
                pincode VARCHAR(10) NOT NULL,
                is_default TINYINT(1) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_customer_addresses_customer FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
            )""")
            with conn.cursor() as cur:
                for stmt in statements:
                    cur.execute(stmt)
            conn.commit()
        else:
            for stmt in sqlite_ddl:
                conn.execute(stmt)
            conn.commit()
        _ensure_payment_schema(conn, engine)
        _ensure_review_schema(conn, engine)
        _ensure_storefront_schema(conn, engine)
    finally:
        conn.close()

    _seed_initial_data()


def _ensure_payment_schema(conn, engine):
    """Safely migrate existing orders/order_items tables with new integer-paise & payment columns."""
    order_columns = [
        ("order_number", "VARCHAR(32) NULL", "TEXT NULL"),
        ("subtotal_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("discount_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("shipping_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("tax_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("grand_total_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("currency", "VARCHAR(10) NOT NULL DEFAULT 'INR'", "TEXT NOT NULL DEFAULT 'INR'"),
        ("advance_amount_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("remaining_amount_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("advance_paid", "TINYINT(1) NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("customer_utr", "VARCHAR(64) NULL", "TEXT NULL"),
        ("transaction_ref", "VARCHAR(64) NULL", "TEXT NULL"),
    ]
    item_columns = [
        ("unit_price_minor", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
    ]
    if engine == "sqlite":
        existing_order_cols = {row[1] for row in conn.execute("PRAGMA table_info(orders)").fetchall()}
        for col, _, sqlite_type in order_columns:
            if col not in existing_order_cols:
                conn.execute(f"ALTER TABLE orders ADD COLUMN {col} {sqlite_type}")
        existing_item_cols = {row[1] for row in conn.execute("PRAGMA table_info(order_items)").fetchall()}
        for col, _, sqlite_type in item_columns:
            if col not in existing_item_cols:
                conn.execute(f"ALTER TABLE order_items ADD COLUMN {col} {sqlite_type}")
        conn.commit()
    else:
        with conn.cursor() as cur:
            cur.execute("SHOW COLUMNS FROM orders")
            existing_order_cols = {row["Field"] for row in cur.fetchall()}
            for col, mysql_type, _ in order_columns:
                if col not in existing_order_cols:
                    cur.execute(f"ALTER TABLE orders ADD COLUMN {col} {mysql_type}")
            cur.execute("SHOW COLUMNS FROM order_items")
            existing_item_cols = {row["Field"] for row in cur.fetchall()}
            for col, mysql_type, _ in item_columns:
                if col not in existing_item_cols:
                    cur.execute(f"ALTER TABLE order_items ADD COLUMN {col} {mysql_type}")
        conn.commit()


def _ensure_review_schema(conn, engine):
    """Create the product review table on existing and new databases."""
    if engine == "sqlite":
        conn.execute("""CREATE TABLE IF NOT EXISTS product_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
            review_text TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(order_id, product_id),
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        )""")
    else:
        with conn.cursor() as cur:
            cur.execute("""CREATE TABLE IF NOT EXISTS product_reviews (
                id INT AUTO_INCREMENT PRIMARY KEY,
                customer_id INT NOT NULL,
                order_id INT NOT NULL,
                product_id INT NOT NULL,
                rating TINYINT NOT NULL,
                review_text TEXT NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uq_review_order_product (order_id, product_id),
                CONSTRAINT fk_product_reviews_customer FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
                CONSTRAINT fk_product_reviews_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                CONSTRAINT fk_product_reviews_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
    conn.commit()


def _seed_initial_data():
    # Seed default store payment settings safely (never overwrite existing admin config)
    settings = query_one("SELECT id FROM store_settings WHERE id = %s", (1,))
    if not settings:
        env_upi_id = (os.environ.get("UPI_ID") or "").strip()
        env_payee = (os.environ.get("UPI_PAYEE_NAME") or "CLAY CART").strip() or "CLAY CART"
        is_prod = os.environ.get("FLASK_ENV") == "production"
        if env_upi_id:
            upi_enabled, upi_id = 1, env_upi_id
        elif not is_prod:
            # Ready out-of-the-box for local demo / presentation; admin can update in Settings
            upi_enabled, upi_id = 1, "claycart.demo@okaxis"
        else:
            upi_enabled, upi_id = 0, ""
        execute_query(
            """INSERT INTO store_settings
               (id, upi_enabled, upi_id, upi_payee_name, cod_enabled, currency, shipping_minor, tax_rate_bps)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (1, upi_enabled, upi_id, env_payee, 1, "INR", 0, 0),
        )
    # Seed default admin if missing
    admin = query_one("SELECT id FROM administrators WHERE username = %s", ("admin",))
    if not admin:
        # Never seed a predictable production administrator account.
        username = os.environ.get("CLAY_CART_ADMIN_USERNAME")
        password = os.environ.get("CLAY_CART_ADMIN_PASSWORD")
        if username and password and len(password) >= 12:
            execute_query(
                "INSERT INTO administrators (username, full_name, password_hash) VALUES (%s, %s, %s)",
                (username, "Clay Cart Administrator", generate_password_hash(password)),
            )
        elif os.environ.get("FLASK_ENV") != "production":
            execute_query(
                "INSERT INTO administrators (username, full_name, password_hash) VALUES (%s, %s, %s)",
                ("admin", "Clay Cart Demo Administrator", generate_password_hash("admin123")),
            )

    # Seed sample customer if missing
    cust = query_one("SELECT id FROM customers WHERE email = %s", ("aarav@example.com",))
    if not cust:
        execute_query(
            "INSERT INTO customers (full_name, email, phone, password_hash) VALUES (%s, %s, %s, %s)",
            ("Aarav Sharma", "aarav@example.com", "9876543210", generate_password_hash("customer123")),
        )

    # Ensure all canonical categories exist while preserving existing IDs,
    # products, and orders.
    existing_cat_names = {row["name"] for row in query_all("SELECT name FROM categories")}
    for name, desc, img in CATEGORIES:
        if name not in existing_cat_names:
            execute_query(
                "INSERT INTO categories (name, description, image_file) VALUES (%s, %s, %s)",
                (name, desc, img),
            )
        else:
            execute_query(
                "UPDATE categories SET description = %s, image_file = %s WHERE name = %s",
                (desc, img, name),
            )

    # Top-up and refresh the canonical customer-facing catalogue without deleting orders.
    _ensure_category_catalogue()

    # Ensure every product has a corresponding inventory row (safe, non-destructive).
    engine = get_db_engine()
    if engine == "sqlite":
        execute_query(
            """INSERT OR IGNORE INTO inventory (product_id, available_stock, low_stock_threshold)
               SELECT id, stock_quantity, 5 FROM products"""
        )
    else:
        execute_query(
            """INSERT IGNORE INTO inventory (product_id, available_stock, low_stock_threshold)
               SELECT id, stock_quantity, 5 FROM products"""
        )


def _ensure_category_catalogue():
    """Insert catalogue products until every listed category is well stocked.

    Idempotent: a product is matched by (category, name), so repeated startups
    or a partially seeded database never create duplicates.
    """
    category_rows = query_all("SELECT id, name FROM categories")
    ids_by_name = {row["name"]: row["id"] for row in category_rows}

    for category_name, items in CATEGORY_CATALOGUE.items():
        category_id = ids_by_name.get(category_name)
        if category_id is None:
            continue

        existing_rows = query_all(
            "SELECT id, name FROM products WHERE category_id = %s", (category_id,)
        )
        existing_by_name = {row["name"]: row["id"] for row in existing_rows}
        reusable_ids = [row["id"] for row in existing_rows]
        used_ids = set()

        for name, description, clay_type, price, stock, image_file, featured in items:
            product_id = existing_by_name.get(name)
            if product_id is not None:
                used_ids.add(product_id)
                # Refresh descriptions and image paths without changing live price or stock.
                execute_query(
                    """UPDATE products
                       SET description = %s, clay_type = %s, image_url = %s, is_featured = %s
                       WHERE id = %s""",
                    (description, clay_type, image_file, featured, product_id),
                )
                continue

            # Reuse an old catalogue row only when no order references it. This avoids
            # leaving obsolete demo products visible while preserving order history.
            for candidate_id in reusable_ids:
                if candidate_id in used_ids:
                    continue
                linked_order = query_one(
                    "SELECT id FROM order_items WHERE product_id = %s LIMIT 1", (candidate_id,)
                )
                if not linked_order:
                    product_id = candidate_id
                    break

            if product_id is not None:
                used_ids.add(product_id)
                execute_query(
                    """UPDATE products
                       SET name = %s, description = %s, clay_type = %s, price = %s,
                           stock_quantity = %s, image_url = %s, is_featured = %s
                       WHERE id = %s""",
                    (name, description, clay_type, price, stock, image_file, featured, product_id),
                )
                execute_query(
                    "UPDATE inventory SET available_stock = %s WHERE product_id = %s",
                    (stock, product_id),
                )
                continue

            product_id = execute_query(
                """INSERT INTO products
                   (category_id, name, description, clay_type, price, stock_quantity, image_url, is_featured)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (category_id, name, description, clay_type, price, stock, image_file, featured),
            )
            execute_query(
                "INSERT INTO inventory (product_id, available_stock, low_stock_threshold) VALUES (%s, %s, %s)",
                (product_id, stock, 5),
            )


def _ensure_storefront_schema(conn, engine):
    """Create persistent customer wishlist and contact-inquiry tables."""
    if engine == "sqlite":
        conn.execute("""CREATE TABLE IF NOT EXISTS wishlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(customer_id, product_id),
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NULL,
            topic TEXT NOT NULL, message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'New',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
    else:
        with conn.cursor() as cur:
            cur.execute("""CREATE TABLE IF NOT EXISTS wishlists (
                id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL,
                product_id INT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uq_wishlist_customer_product (customer_id, product_id),
                CONSTRAINT fk_wishlist_customer FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
                CONSTRAINT fk_wishlist_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
            cur.execute("""CREATE TABLE IF NOT EXISTS contact_messages (
                id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(120) NOT NULL,
                email VARCHAR(190) NOT NULL, phone VARCHAR(30) NULL,
                topic VARCHAR(120) NOT NULL, message TEXT NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'New',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
    conn.commit()
