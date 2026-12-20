"""
Full catalogue reset:
- Delete all existing products + inventory
- Set categories to the 8 new ones
- Seed 5 products per category (40 total)
Run: python database/reset_catalogue.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DB_ENGINE", "sqlite")
os.environ.setdefault("FLASK_ENV", "development")

from database.db import query_all, execute_query, get_connection, get_db_engine

engine = get_db_engine()

def run(sql, params=()):
    adapted = sql.replace("%s", "?") if engine == "sqlite" else sql
    conn = get_connection()
    try:
        if engine == "sqlite":
            conn.execute(adapted, params)
            conn.commit()
        else:
            with conn.cursor() as cur:
                cur.execute(adapted, params)
            conn.commit()
    finally:
        conn.close()

# ── 1. Wipe products + inventory (keep orders intact) ────────────────────────
print("Clearing products & inventory...")
run("DELETE FROM inventory")
run("DELETE FROM cart_items")
run("DELETE FROM order_items")
run("DELETE FROM shipping_details")
run("DELETE FROM orders")
run("DELETE FROM products")

# ── 2. Set the 8 categories ───────────────────────────────────────────────────
print("Setting categories...")
run("DELETE FROM categories")

CATEGORIES = [
    ("Clay Pots",            "Handcrafted terracotta pots for cooking, storage and everyday use.",        "prod-clay-handi.jpg"),
    ("Clay Water Bottles",   "Natural cooling earthen bottles, matkas and narrow-neck surahis.",          "prod-water-matka.jpg"),
    ("Kitchenware",          "Clay bowls, plates, cups, kadais and serving dishes for healthy cooking.",  "prod-kitchenware.jpg"),
    ("Home Decor",           "Decorative clay showpieces, wall hangings, sculptures and urli bowls.",     "hero-pottery.jpg"),
    ("Planters & Garden Pots","Round planters, hanging pots, bonsai pots and garden pot sets.",           "prod-kitchenware.jpg"),
    ("Diyas & Lamps",        "Traditional diyas, decorative lamp sets and festival oil lamps.",           "prod-earthen-diyas.jpg"),
    ("Dinnerware",           "Clay dinner plates, sets, mugs, soup bowls and serving bowls.",             "prod-kulhad-set.jpg"),
    ("Pooja Items",          "Clay Ganesh idols, agarbatti stands, samai, kalash and pooja diyas.",       "prod-earthen-diyas.jpg"),
]

for name, desc, img in CATEGORIES:
    execute_query(
        "INSERT INTO categories (name, description, image_file) VALUES (%s, %s, %s)",
        (name, desc, img)
    )
    print(f"  + {name}")

# ── 3. Load category IDs ──────────────────────────────────────────────────────
cats = {c["name"]: c["id"] for c in query_all("SELECT id, name FROM categories")}

# ── 4. Seed 5 products per category ──────────────────────────────────────────
# (category, name, description, clay_type, price, stock, image, featured)
PRODUCTS = [
    # ── Clay Pots ─────────────────────────────────────────────────────────────
    ("Clay Pots", "Traditional Water Pot",
     "Classic hand-thrown terracotta water pot that keeps water naturally cool and fresh.",
     "Natural Red Terracotta", 449, 20, "catalogue/p-matka-rajasthani.svg", 1),

    ("Clay Pots", "Matka",
     "Wide-bodied earthen matka for storing drinking water — cools naturally without electricity.",
     "Porous Cooling Terracotta", 349, 30, "catalogue/p-matka-family.svg", 0),

    ("Clay Pots", "Clay Cooking Pot",
     "Seasoned terracotta cooking pot for slow-cooked dals, curries and rice dishes.",
     "Seasoned Cooking Terracotta", 599, 15, "catalogue/p-handi-biryani.svg", 1),

    ("Clay Pots", "Clay Storage Pot",
     "Large-capacity clay storage pot for grains, pickles, jaggery and dry goods.",
     "Coarse River Clay", 799, 10, "catalogue/p-doli-jar.svg", 0),

    ("Clay Pots", "Handi Pot",
     "Traditional handi-shaped pot for biryani, dal and slow-cooked gravies.",
     "Unglazed Red River Clay", 649, 18, "catalogue/p-dal-handi.svg", 0),

    # ── Clay Water Bottles ────────────────────────────────────────────────────
    ("Clay Water Bottles", "Traditional Clay Bottle",
     "Handcrafted clay bottle that keeps water cool and mineral-rich throughout the day.",
     "Porous Cooling Terracotta", 299, 25, "catalogue/p-surahi-table.svg", 1),

    ("Clay Water Bottles", "Fridge Water Bottle",
     "Slim terracotta bottle sized to fit refrigerator door shelves — cool and chemical-free.",
     "Fine Kiln-Fired Terracotta", 349, 20, "catalogue/p-fridge-bottle.svg", 0),

    ("Clay Water Bottles", "Narrow-Neck Clay Bottle",
     "Elegant narrow-neck surahi designed for dining tables and bedside use.",
     "Porous Cooling Terracotta", 399, 15, "catalogue/p-surahi-lid.svg", 1),

    ("Clay Water Bottles", "Handmade Terracotta Bottle",
     "Artisan wheel-thrown bottle with a natural earthy finish and comfortable grip.",
     "Natural Alluvial Clay", 449, 12, "catalogue/p-ghada-antique.svg", 0),

    ("Clay Water Bottles", "Matka Water Bottle",
     "Compact matka-style bottle for offices and travel — keeps water fresh and cool.",
     "Porous Cooling Terracotta", 279, 35, "catalogue/p-matka-mini.svg", 0),

    # ── Kitchenware ───────────────────────────────────────────────────────────
    ("Kitchenware", "Clay Bowl",
     "Deep terracotta bowl for serving soups, dals, curries and desserts.",
     "Burnished Red Terracotta", 199, 30, "catalogue/p-serving-bowl.svg", 1),

    ("Kitchenware", "Clay Plate",
     "Flat clay plate with a raised rim for chapatis, rice dishes and snacks.",
     "Natural Alluvial Clay", 249, 25, "catalogue/p-tawa-roti.svg", 0),

    ("Kitchenware", "Clay Cup",
     "Hand-thrown kulhad-style cup that enhances the aroma of chai and coffee.",
     "Natural Alluvial Clay", 149, 50, "catalogue/p-kulhad-set.svg", 1),

    ("Kitchenware", "Clay Serving Dish",
     "Wide serving dish for presenting dals, sabzis and salads at the table.",
     "Burnished Red Terracotta", 349, 18, "catalogue/p-dahi-tawa-combo.svg", 0),

    ("Kitchenware", "Clay Kadai",
     "Seasoned clay kadai for slow-simmered curries with even, gentle heat distribution.",
     "Seasoned Cooking Terracotta", 699, 12, "catalogue/p-kadhai-cooking.svg", 0),

    # ── Home Decor ────────────────────────────────────────────────────────────
    ("Home Decor", "Decorative Clay Showpiece",
     "Hand-crafted terracotta showpiece that adds a warm, earthy character to any room.",
     "Burnished Red Terracotta", 549, 15, "catalogue/p-vase-table.svg", 1),

    ("Home Decor", "Terracotta Wall Hanging",
     "Handmade clay wall panel with traditional motifs — ideal for living rooms and corridors.",
     "Fine Kiln-Fired Terracotta", 899, 8, "catalogue/p-wall-art-panel.svg", 1),

    ("Home Decor", "Clay Sculpture",
     "Artisan clay sculpture capturing traditional Indian folk art in earthy terracotta.",
     "Pure Riverbank Clay", 749, 6, "catalogue/p-nativity-art.svg", 0),

    ("Home Decor", "Decorative Urli",
     "Wide clay urli bowl for floating flowers and candles — perfect for entrances and tables.",
     "Burnished Red Terracotta", 649, 10, "catalogue/p-urli-bowl.svg", 0),

    ("Home Decor", "Handmade Clay Figurine",
     "Delicate hand-moulded clay figurine with natural earthy finish for shelves and displays.",
     "Fine Kiln-Fired Terracotta", 449, 14, "catalogue/p-photo-frame.svg", 0),

    # ── Planters & Garden Pots ────────────────────────────────────────────────
    ("Planters & Garden Pots", "Round Clay Planter",
     "Breathable round terracotta planter — perfect for herbs, succulents and flowering plants.",
     "Natural Alluvial Clay", 299, 30, "catalogue/p-planter-medium.svg", 1),

    ("Planters & Garden Pots", "Hanging Clay Pot",
     "Lightweight hanging clay pot with drainage hole — ideal for balconies and verandahs.",
     "Fine Kiln-Fired Terracotta", 349, 20, "catalogue/p-planter-painted.svg", 0),

    ("Planters & Garden Pots", "Terracotta Flower Pot",
     "Classic terracotta flower pot that promotes healthy root growth through natural aeration.",
     "Natural Alluvial Clay", 199, 45, "catalogue/p-planter-medium.svg", 0),

    ("Planters & Garden Pots", "Bonsai Pot",
     "Shallow wide-mouthed clay tray perfectly proportioned for bonsai and miniature gardens.",
     "Burnished Red Terracotta", 499, 12, "catalogue/p-tawa-roti.svg", 0),

    ("Planters & Garden Pots", "Garden Pot Set",
     "Set of three graduated clay pots for arranging herbs, flowers or succulents together.",
     "Natural Alluvial Clay", 749, 10, "catalogue/p-mini-vases.svg", 1),

    # ── Diyas & Lamps ─────────────────────────────────────────────────────────
    ("Diyas & Lamps", "Traditional Clay Diya",
     "Classic hand-shaped clay oil lamp for daily puja and festive lighting.",
     "Pure Riverbank Clay", 59, 100, "catalogue/p-diya-single.svg", 0),

    ("Diyas & Lamps", "Decorative Diya Set",
     "Set of five beautifully carved diyas for Diwali, navratri and special occasions.",
     "Fine Kiln-Fired Terracotta", 249, 40, "catalogue/p-diya-carved-set.svg", 1),

    ("Diyas & Lamps", "Terracotta Table Lamp",
     "Handmade clay table lamp with a warm amber glow — ideal for bedrooms and study corners.",
     "Natural Alluvial Clay", 899, 8, "catalogue/p-diya-kandeel.svg", 1),

    ("Diyas & Lamps", "Clay Oil Lamp",
     "Deep-bowled clay oil lamp that holds enough oil for all-night burning during festivals.",
     "Pure Riverbank Clay", 149, 55, "catalogue/p-diya-akhand.svg", 0),

    ("Diyas & Lamps", "Festival Diya",
     "Pack of ten clay diyas perfect for Diwali rangoli arrangements and door decoration.",
     "Fine Kiln-Fired Terracotta", 199, 60, "catalogue/p-diya-lakshmi.svg", 0),

    # ── Dinnerware ────────────────────────────────────────────────────────────
    ("Dinnerware", "Clay Dinner Plate",
     "Full-size flat clay dinner plate for healthy, chemical-free everyday meals.",
     "Burnished Red Terracotta", 299, 25, "catalogue/p-tawa-roti.svg", 1),

    ("Dinnerware", "Clay Dinner Set",
     "Complete clay dinner set with plates, bowls and cups — eco-friendly dining for four.",
     "Natural Alluvial Clay", 1499, 8, "catalogue/p-serving-bowl.svg", 1),

    ("Dinnerware", "Clay Mug",
     "Sturdy clay mug that keeps beverages warm and adds an earthy flavour to every sip.",
     "Fine Kiln-Fired Terracotta", 199, 35, "catalogue/p-chai-kettle.svg", 0),

    ("Dinnerware", "Clay Soup Bowl",
     "Deep wide clay soup bowl that retains heat and enhances the natural taste of broths.",
     "Burnished Red Terracotta", 249, 20, "catalogue/p-soup-pot.svg", 0),

    ("Dinnerware", "Clay Serving Bowl",
     "Large clay serving bowl for gravies, raita, salads and sharing dishes at the table.",
     "Natural Alluvial Clay", 349, 18, "catalogue/p-casserole.svg", 0),

    # ── Pooja Items ───────────────────────────────────────────────────────────
    ("Pooja Items", "Clay Ganesh Idol",
     "Hand-moulded clay Ganesh idol — eco-friendly and fully immersible for Ganesh Chaturthi.",
     "Fine Kiln-Fired Terracotta", 349, 20, "catalogue/p-nativity-art.svg", 1),

    ("Pooja Items", "Clay Agarbatti Stand",
     "Simple and elegant clay incense stick holder for daily puja and meditation spaces.",
     "Pure Riverbank Clay", 149, 40, "catalogue/p-spice-box.svg", 0),

    ("Pooja Items", "Clay Samai",
     "Traditional clay samai (oil lamp stand) with five wicks for aarti and special rituals.",
     "Fine Kiln-Fired Terracotta", 449, 15, "catalogue/p-panchmukhi-lamp.svg", 1),

    ("Pooja Items", "Clay Kalash",
     "Sacred clay kalash with mango leaf holder for griha pravesh, weddings and daily puja.",
     "Fine Kiln-Fired Terracotta", 599, 12, "catalogue/p-kalash-puja.svg", 0),

    ("Pooja Items", "Clay Pooja Diya",
     "Wide-mouthed deep clay diya designed for long-burning akhand jyot during festivals.",
     "Pure Riverbank Clay", 99, 80, "catalogue/p-diya-dome.svg", 0),
]

print(f"\nSeeding {len(PRODUCTS)} products...")
for category, name, desc, clay, price, stock, img, featured in PRODUCTS:
    cat_id = cats.get(category)
    if not cat_id:
        print(f"  SKIP (no cat): {name}")
        continue
    pid = execute_query(
        """INSERT INTO products
           (category_id, name, description, clay_type, price, stock_quantity, image_url, is_featured)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
        (cat_id, name, desc, clay, price, stock, img, featured)
    )
    execute_query(
        "INSERT INTO inventory (product_id, available_stock, low_stock_threshold) VALUES (%s,%s,%s)",
        (pid, stock, 5)
    )
    print(f"  + [{category}] {name}")

print("\nDone!")
for c in query_all("SELECT id, name FROM categories ORDER BY id"):
    n = query_all("SELECT COUNT(*) AS n FROM products WHERE category_id=%s", (c["id"],))[0]["n"]
    print(f"  [{c['id']}] {c['name']}  ({n} products)")
