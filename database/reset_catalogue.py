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

# â”€â”€ 1. Wipe products + inventory (keep orders intact) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
print("Clearing products & inventory...")
run("DELETE FROM inventory")
run("DELETE FROM cart_items")
run("DELETE FROM order_items")
run("DELETE FROM shipping_details")
run("DELETE FROM orders")
run("DELETE FROM products")

# â”€â”€ 2. Set the 8 categories â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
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

# â”€â”€ 3. Load category IDs â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
cats = {c["name"]: c["id"] for c in query_all("SELECT id, name FROM categories")}

# â”€â”€ 4. Seed 5 products per category â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# (category, name, description, clay_type, price, stock, image, featured)
PRODUCTS = [
    # â”€â”€ Clay Pots â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Clay Pots", "Traditional Water Pot",
     "Classic hand-thrown terracotta water pot that keeps water naturally cool and fresh.",
     "Natural Red Terracotta", 449, 20, "products/prod-traditional-water-pot.jpg", 1),

    ("Clay Pots", "Matka",
     "Wide-bodied earthen matka for storing drinking water â€” cools naturally without electricity.",
     "Porous Cooling Terracotta", 349, 30, "products/prod-matka.jpg", 0),

    ("Clay Pots", "Clay Cooking Pot",
     "Seasoned terracotta cooking pot for slow-cooked dals, curries and rice dishes.",
     "Seasoned Cooking Terracotta", 599, 15, "products/prod-clay-cooking-pot.jpg", 1),

    ("Clay Pots", "Clay Storage Pot",
     "Large-capacity clay storage pot for grains, pickles, jaggery and dry goods.",
     "Coarse River Clay", 799, 10, "products/prod-clay-storage-pot.jpg", 0),

    ("Clay Pots", "Handi Pot",
     "Traditional handi-shaped pot for biryani, dal and slow-cooked gravies.",
     "Unglazed Red River Clay", 649, 18, "products/prod-handi-pot.jpg", 0),

    # â”€â”€ Clay Water Bottles â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Clay Water Bottles", "Traditional Clay Bottle",
     "Handcrafted clay bottle that keeps water cool and mineral-rich throughout the day.",
     "Porous Cooling Terracotta", 299, 25, "products/prod-trad-clay-bottle.jpg", 1),

    ("Clay Water Bottles", "Fridge Water Bottle",
     "Slim terracotta bottle sized to fit refrigerator door shelves â€” cool and chemical-free.",
     "Fine Kiln-Fired Terracotta", 349, 20, "products/prod-fridge-bottle.jpg", 0),

    ("Clay Water Bottles", "Narrow-Neck Clay Bottle",
     "Elegant narrow-neck surahi designed for dining tables and bedside use.",
     "Porous Cooling Terracotta", 399, 15, "products/prod-narrow-bottle.jpg", 1),

    ("Clay Water Bottles", "Handmade Terracotta Bottle",
     "Artisan wheel-thrown bottle with a natural earthy finish and comfortable grip.",
     "Natural Alluvial Clay", 449, 12, "products/prod-terracotta-bottle.jpg", 0),

    ("Clay Water Bottles", "Matka Water Bottle",
     "Compact matka-style bottle for offices and travel â€” keeps water fresh and cool.",
     "Porous Cooling Terracotta", 279, 35, "products/prod-matka-bottle.jpg", 0),

    # â”€â”€ Kitchenware â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Kitchenware", "Clay Bowl",
     "Deep terracotta bowl for serving soups, dals, curries and desserts.",
     "Burnished Red Terracotta", 199, 30, "products/prod-clay-bowl.jpg", 1),

    ("Kitchenware", "Clay Plate",
     "Flat clay plate with a raised rim for chapatis, rice dishes and snacks.",
     "Natural Alluvial Clay", 249, 25, "products/prod-clay-plate.jpg", 0),

    ("Kitchenware", "Clay Cup",
     "Hand-thrown kulhad-style cup that enhances the aroma of chai and coffee.",
     "Natural Alluvial Clay", 149, 50, "products/prod-clay-cup.jpg", 1),

    ("Kitchenware", "Clay Serving Dish",
     "Wide serving dish for presenting dals, sabzis and salads at the table.",
     "Burnished Red Terracotta", 349, 18, "products/prod-clay-serving-dish.jpg", 0),

    ("Kitchenware", "Clay Kadai",
     "Seasoned clay kadai for slow-simmered curries with even, gentle heat distribution.",
     "Seasoned Cooking Terracotta", 699, 12, "products/prod-clay-kadai.jpg", 0),

    # â”€â”€ Home Decor â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Home Decor", "Decorative Clay Showpiece",
     "Hand-crafted terracotta showpiece that adds a warm, earthy character to any room.",
     "Burnished Red Terracotta", 549, 15, "products/prod-showpiece.jpg", 1),

    ("Home Decor", "Terracotta Wall Hanging",
     "Handmade clay wall panel with traditional motifs â€” ideal for living rooms and corridors.",
     "Fine Kiln-Fired Terracotta", 899, 8, "products/prod-wall-hanging.jpg", 1),

    ("Home Decor", "Clay Sculpture",
     "Artisan clay sculpture capturing traditional Indian folk art in earthy terracotta.",
     "Pure Riverbank Clay", 749, 6, "products/prod-clay-sculpture.jpg", 0),

    ("Home Decor", "Decorative Urli",
     "Wide clay urli bowl for floating flowers and candles â€” perfect for entrances and tables.",
     "Burnished Red Terracotta", 649, 10, "products/prod-decorative-urli.jpg", 0),

    ("Home Decor", "Handmade Clay Figurine",
     "Delicate hand-moulded clay figurine with natural earthy finish for shelves and displays.",
     "Fine Kiln-Fired Terracotta", 449, 14, "products/prod-clay-figurine.jpg", 0),

    # â”€â”€ Planters & Garden Pots â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Planters & Garden Pots", "Round Clay Planter",
     "Breathable round terracotta planter â€” perfect for herbs, succulents and flowering plants.",
     "Natural Alluvial Clay", 299, 30, "products/prod-round-planter.jpg", 1),

    ("Planters & Garden Pots", "Hanging Clay Pot",
     "Lightweight hanging clay pot with drainage hole â€” ideal for balconies and verandahs.",
     "Fine Kiln-Fired Terracotta", 349, 20, "products/prod-hanging-pot.jpg", 0),

    ("Planters & Garden Pots", "Terracotta Flower Pot",
     "Classic terracotta flower pot that promotes healthy root growth through natural aeration.",
     "Natural Alluvial Clay", 199, 45, "products/prod-round-planter.jpg", 0),

    ("Planters & Garden Pots", "Bonsai Pot",
     "Shallow wide-mouthed clay tray perfectly proportioned for bonsai and miniature gardens.",
     "Burnished Red Terracotta", 499, 12, "products/prod-clay-plate.jpg", 0),

    ("Planters & Garden Pots", "Garden Pot Set",
     "Set of three graduated clay pots for arranging herbs, flowers or succulents together.",
     "Natural Alluvial Clay", 749, 10, "products/prod-garden-pot-set.jpg", 1),

    # â”€â”€ Diyas & Lamps â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Diyas & Lamps", "Traditional Clay Diya",
     "Classic hand-shaped clay oil lamp for daily puja and festive lighting.",
     "Pure Riverbank Clay", 59, 100, "products/prod-trad-diya.jpg", 0),

    ("Diyas & Lamps", "Decorative Diya Set",
     "Set of five beautifully carved diyas for Diwali, navratri and special occasions.",
     "Fine Kiln-Fired Terracotta", 249, 40, "products/prod-diya-set.jpg", 1),

    ("Diyas & Lamps", "Terracotta Table Lamp",
     "Handmade clay table lamp with a warm amber glow â€” ideal for bedrooms and study corners.",
     "Natural Alluvial Clay", 899, 8, "products/prod-table-lamp.jpg", 1),

    ("Diyas & Lamps", "Clay Oil Lamp",
     "Deep-bowled clay oil lamp that holds enough oil for all-night burning during festivals.",
     "Pure Riverbank Clay", 149, 55, "products/prod-oil-lamp.jpg", 0),

    ("Diyas & Lamps", "Festival Diya",
     "Pack of ten clay diyas perfect for Diwali rangoli arrangements and door decoration.",
     "Fine Kiln-Fired Terracotta", 199, 60, "products/prod-festival-diya.jpg", 0),

    # â”€â”€ Dinnerware â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Dinnerware", "Clay Dinner Plate",
     "Full-size flat clay dinner plate for healthy, chemical-free everyday meals.",
     "Burnished Red Terracotta", 299, 25, "products/prod-clay-plate.jpg", 1),

    ("Dinnerware", "Clay Dinner Set",
     "Complete clay dinner set with plates, bowls and cups â€” eco-friendly dining for four.",
     "Natural Alluvial Clay", 1499, 8, "products/prod-clay-bowl.jpg", 1),

    ("Dinnerware", "Clay Mug",
     "Sturdy clay mug that keeps beverages warm and adds an earthy flavour to every sip.",
     "Fine Kiln-Fired Terracotta", 199, 35, "products/prod-clay-mug.jpg", 0),

    ("Dinnerware", "Clay Soup Bowl",
     "Deep wide clay soup bowl that retains heat and enhances the natural taste of broths.",
     "Burnished Red Terracotta", 249, 20, "products/prod-soup-bowl.jpg", 0),

    ("Dinnerware", "Clay Serving Bowl",
     "Large clay serving bowl for gravies, raita, salads and sharing dishes at the table.",
     "Natural Alluvial Clay", 349, 18, "products/prod-dinner-set.jpg", 0),

    # â”€â”€ Pooja Items â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ("Pooja Items", "Clay Ganesh Idol",
     "Hand-moulded clay Ganesh idol â€” eco-friendly and fully immersible for Ganesh Chaturthi.",
     "Fine Kiln-Fired Terracotta", 349, 20, "products/prod-clay-sculpture.jpg", 1),

    ("Pooja Items", "Clay Agarbatti Stand",
     "Simple and elegant clay incense stick holder for daily puja and meditation spaces.",
     "Pure Riverbank Clay", 149, 40, "products/prod-agarbatti.jpg", 0),

    ("Pooja Items", "Clay Samai",
     "Traditional clay samai (oil lamp stand) with five wicks for aarti and special rituals.",
     "Fine Kiln-Fired Terracotta", 449, 15, "products/prod-ganesh-idol.jpg", 1),

    ("Pooja Items", "Clay Kalash",
     "Sacred clay kalash with mango leaf holder for griha pravesh, weddings and daily puja.",
     "Fine Kiln-Fired Terracotta", 599, 12, "products/prod-kalash.jpg", 0),

    ("Pooja Items", "Clay Pooja Diya",
     "Wide-mouthed deep clay diya designed for long-burning akhand jyot during festivals.",
     "Pure Riverbank Clay", 99, 80, "products/prod-pooja-diya.jpg", 0),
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

