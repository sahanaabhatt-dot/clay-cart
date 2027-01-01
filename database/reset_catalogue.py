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

# Clay Cart catalogue setup
print("Clearing products & inventory...")
run("DELETE FROM inventory")
run("DELETE FROM cart_items")
run("DELETE FROM order_items")
run("DELETE FROM shipping_details")
run("DELETE FROM orders")
run("DELETE FROM products")

# Catalogue section
print("Setting categories...")
run("DELETE FROM categories")

CATEGORIES = [
    ("Clay Pots",             "Handcrafted terracotta pots for cooking, storage and everyday use.",        "categories/cat-clay-pots.jpg"),
    ("Clay Water Bottles",    "Natural cooling earthen bottles, matkas and narrow-neck surahis.",          "categories/cat-water-bottles.jpg"),
    ("Kitchenware",           "Clay bowls, plates, cups, kadais and serving dishes for healthy cooking.",  "categories/cat-kitchenware.jpg"),
    ("Home Decor",            "Decorative clay showpieces, wall hangings, sculptures and urli bowls.",     "categories/cat-home-decor.jpg"),
    ("Planters & Garden Pots","Round planters, hanging pots, bonsai pots and garden pot sets.",            "categories/cat-planters.jpg"),
    ("Diyas & Lamps",         "Traditional diyas, decorative lamp sets and festival oil lamps.",           "categories/cat-diyas.jpg"),
    ("Dinnerware",            "Clay dinner plates, sets, mugs, soup bowls and serving bowls.",             "categories/cat-dinnerware.jpg"),
    ("Pooja Items",           "Clay Ganesh idols, agarbatti stands, samai, kalash and pooja diyas.",       "categories/cat-pooja.jpg"),
]

for name, desc, img in CATEGORIES:
    execute_query(
        "INSERT INTO categories (name, description, image_file) VALUES (%s, %s, %s)",
        (name, desc, img)
    )
    print(f"  + {name}")

# Catalogue section
cats = {c["name"]: c["id"] for c in query_all("SELECT id, name FROM categories")}

# Catalogue section
# Catalogue section
PRODUCTS = [
    # Clay Pots — everyday earthenware and cooking vessels
    ("Clay Pots", "Traditional Water Ghada", "Hand-thrown earthen water pot with a wide body and narrow mouth for storing drinking water.", "Natural red terracotta", 449, 20, "catalogue/antique-finish-water-ghada-12l.svg", 1),
    ("Clay Pots", "Family Cooling Matka", "Porous unglazed clay matka traditionally used to keep drinking water naturally cool.", "Porous terracotta", 549, 18, "catalogue/carved-rajasthani-cooling-matka-10l.svg", 1),
    ("Clay Pots", "Terracotta Dal Handi", "Lidded earthen handi made for slow cooking dals, vegetables and traditional gravies.", "Cooking-grade terracotta", 699, 14, "catalogue/terracotta-dal-cooking-handi-with-lid-3l.svg", 1),
    ("Clay Pots", "Clay Biryani Handi", "Traditional deep clay handi with lid for dum-style rice dishes and slow cooking.", "Cooking-grade terracotta", 799, 12, "catalogue/jaipur-terracotta-biryani-handi-2-5l.svg", 0),
    ("Clay Pots", "Clay Casserole Pot", "Lidded earthen casserole for serving and retaining warmth in home-cooked meals.", "Natural terracotta", 649, 16, "catalogue/clay-casserole-hot-pot.svg", 0),

    # Clay Water Bottles — bottles, surahis and water dispensers
    ("Clay Water Bottles", "Terracotta Fridge Bottle Set", "Pair of reusable terracotta bottles for storing water in the refrigerator or on the dining table.", "Fine terracotta", 499, 20, "catalogue/terracotta-fridge-bottle-set-2-pieces.svg", 1),
    ("Clay Water Bottles", "Earthen Table Surahi", "Wheel-thrown long-neck surahi traditionally used for serving cool drinking water.", "Porous terracotta", 599, 15, "catalogue/handcrafted-earthen-table-surahi-2l.svg", 1),
    ("Clay Water Bottles", "Storage Surahi with Lid", "Large covered earthen surahi for storing drinking water at home.", "Porous terracotta", 699, 12, "catalogue/storage-surahi-with-lid-3l.svg", 0),
    ("Clay Water Bottles", "Mini Table Matka", "Compact earthen water pot suitable for a small household or dining table.", "Natural red clay", 299, 25, "catalogue/mini-table-matka-1-5l.svg", 0),
    ("Clay Water Bottles", "Clay Water Cooler with Tap", "Traditional clay water dispenser with a tap for convenient household use.", "Porous terracotta", 999, 8, "catalogue/clay-water-cooler-jug-with-tap.svg", 1),

    # Kitchenware — cookware and food preparation items
    ("Kitchenware", "Clay Cooking Tawa", "Flat earthen tawa for traditional slow heating and serving rotis.", "Cooking-grade clay", 399, 18, "catalogue/clay-cooking-tawa-10-inch.svg", 1),
    ("Kitchenware", "Clay Idli Steamer Plates", "Set of clay steaming plates designed for preparing idlis in a suitable steamer.", "Natural clay", 499, 15, "catalogue/clay-idli-steamer-plates-set-of-2.svg", 0),
    ("Kitchenware", "Clay Spice Box Set", "Pair of lidded clay containers for storing everyday whole spices and masalas.", "Terracotta", 349, 20, "catalogue/clay-spice-boxes-set-of-2.svg", 0),
    ("Kitchenware", "Clay Soup Pot", "Earthen soup pot with side handles for slow simmering and serving.", "Cooking-grade terracotta", 549, 12, "catalogue/clay-soup-pot-with-side-handles.svg", 1),
    ("Kitchenware", "Clay Chicken Handi", "Traditional lidded handi for slow-cooked chicken, vegetables and regional recipes.", "Cooking-grade terracotta", 699, 10, "catalogue/mitti-chicken-handi-2l.svg", 0),

    # Home Decor — decorative pottery and craft pieces
    ("Home Decor", "Rustic Terracotta Urli", "Wide decorative clay urli bowl for flower petals and floating candles.", "Terracotta", 599, 12, "catalogue/rustic-clay-urli-bowl.svg", 1),
    ("Home Decor", "Terracotta Table Vase", "Handmade rustic clay vase for dried flowers or as a standalone decor piece.", "Terracotta", 449, 15, "catalogue/kumharwada-rustic-terracotta-table-vase.svg", 1),
    ("Home Decor", "Mini Display Vase Set", "Set of three small clay vases for shelves, tables and compact spaces.", "Terracotta", 549, 10, "catalogue/set-of-3-mini-display-vases.svg", 0),
    ("Home Decor", "Terracotta Wall Art Panel", "Decorative clay wall panel with traditional handcrafted surface patterns.", "Fired terracotta", 899, 7, "catalogue/p-wall-art-panel.svg", 0),
    ("Home Decor", "Terracotta Wind Chime", "Decorative hanging wind chime made with small clay elements.", "Terracotta", 399, 14, "catalogue/terracotta-wind-chime.svg", 0),

    # Planters & Garden Pots — plant pots and garden accessories
    ("Planters & Garden Pots", "Medium Terracotta Planter", "Breathable clay planter for indoor and outdoor plants; includes a drainage opening.", "Terracotta", 299, 30, "catalogue/terracotta-planter-medium.svg", 1),
    ("Planters & Garden Pots", "Handpainted Planter Set", "Pair of decorated clay planters for balcony plants and home gardens.", "Painted terracotta", 599, 14, "catalogue/handpainted-planters-set-of-2.svg", 1),
    ("Planters & Garden Pots", "Dhaga Clay Pot", "Traditional wheel-thrown clay pot with a simple rustic profile for planting or display.", "Natural clay", 349, 18, "catalogue/kumhar-wheel-thrown-dhaga-pot.svg", 0),
    ("Planters & Garden Pots", "Mini Clay Planter", "Small terracotta planter for succulents, herbs and desk plants.", "Terracotta", 149, 40, "catalogue/p-planter-medium.svg", 0),
    ("Planters & Garden Pots", "Painted Terracotta Planter", "Decorative painted clay planter for indoor plants and balcony corners.", "Painted terracotta", 399, 16, "catalogue/p-planter-painted.svg", 0),

    # Diyas & Lamps — traditional clay lighting
    ("Diyas & Lamps", "Carved Terracotta Diya Set", "Set of five carved clay diyas for festive and everyday oil lighting.", "Fired terracotta", 249, 40, "catalogue/heritage-carved-terracotta-diya-set-pack-of-5.svg", 1),
    ("Diyas & Lamps", "Lotus Clay Diya", "Lotus-shaped clay oil lamp for festive decoration and daily prayers.", "Natural clay", 99, 60, "catalogue/lotus-shaped-clay-diya.svg", 1),
    ("Diyas & Lamps", "Panchmukhi Clay Lamp", "Five-wick traditional clay oil lamp for aarti and festive occasions.", "Fired terracotta", 349, 18, "catalogue/panchmukhi-temple-clay-oil-lamp.svg", 0),
    ("Diyas & Lamps", "Hanging Clay Lantern Diya", "Decorative hanging clay lantern designed to hold a small diya or tealight.", "Terracotta", 399, 12, "catalogue/hanging-clay-lantern-diya.svg", 0),
    ("Diyas & Lamps", "Single Long-Wick Diya", "Deep clay diya suitable for a longer-burning cotton wick with oil.", "Natural clay", 79, 70, "catalogue/single-long-wick-diya.svg", 0),

    # Dinnerware — cups, glasses, bowls and serving sets
    ("Dinnerware", "Kulhad Tea Cup Set", "Set of six traditional unglazed clay kulhads for serving tea.", "Natural unglazed clay", 299, 30, "catalogue/artisan-clay-kulhad-tea-cup-set-set-of-6.svg", 1),
    ("Dinnerware", "Terracotta Glass Set", "Set of six clay drinking glasses for water, buttermilk and other beverages.", "Terracotta", 399, 22, "catalogue/terracotta-glass-set-6-pieces.svg", 1),
    ("Dinnerware", "Terracotta Serving Bowl Set", "Set of four clay serving bowls for snacks, sides and home-cooked dishes.", "Terracotta", 499, 16, "catalogue/terracotta-serving-bowl-set-4-pieces.svg", 0),
    ("Dinnerware", "Clay Roti Warmer", "Lidded earthen container traditionally used to keep rotis warm at the table.", "Terracotta", 549, 12, "catalogue/clay-roti-warmer-pot.svg", 0),
    ("Dinnerware", "Black Clay Curd Pot", "Traditional unglazed black clay pot used for setting curd at home.", "Black clay", 299, 18, "catalogue/black-clay-curd-setting-pot.svg", 0),

    # Pooja Items — पूजा and ceremonial clayware
    ("Pooja Items", "Traditional Clay Kalash", "Traditional clay kalash used in puja, festivals and auspicious ceremonies.", "Natural clay", 249, 25, "catalogue/traditional-kalash-shaped-puja-pot.svg", 1),
    ("Pooja Items", "Wedding Kalash Set", "Pair of decorative clay kalash pots for wedding and housewarming rituals.", "Fired terracotta", 499, 12, "catalogue/wedding-kalash-set-2-pieces.svg", 0),
    ("Pooja Items", "Akhand Jyot Deepak", "Traditional deep clay lamp designed for a steady devotional flame.", "Fired terracotta", 199, 30, "catalogue/akhand-jyot-deepak.svg", 1),
    ("Pooja Items", "Elephant Motif Diya Pair", "Pair of decorative clay diyas with elephant motifs for festive puja decor.", "Terracotta", 249, 18, "catalogue/elephant-motif-diya-pair.svg", 0),
    ("Pooja Items", "Clay Havan Kund", "Small traditional clay fire vessel for havan and other ceremonial rituals.", "Fired clay", 399, 12, "catalogue/p-havan-kund.svg", 0),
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

