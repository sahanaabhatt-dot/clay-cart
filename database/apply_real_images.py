"""Update category and product image_file/image_url in SQLite to use real downloaded images."""
import sqlite3, os

DB = os.path.join(os.path.dirname(__file__), "clay_cart_fallback.db")

CATEGORY_IMAGES = {
    "Clay Pots":              "categories/cat-clay-pots.jpg",
    "Clay Water Bottles":     "categories/cat-water-bottles.jpg",
    "Kitchenware":            "categories/cat-kitchenware.jpg",
    "Home Decor":             "categories/cat-home-decor.jpg",
    "Planters & Garden Pots": "categories/cat-planters.jpg",
    "Diyas & Lamps":          "categories/cat-diyas.jpg",
    "Dinnerware":             "categories/cat-dinnerware.jpg",
    "Pooja Items":            "categories/cat-pooja.jpg",
}

PRODUCT_IMAGES = {
    "Traditional Water Pot":       "products/prod-traditional-water-pot.jpg",
    "Matka":                       "products/prod-matka.jpg",
    "Clay Cooking Pot":            "products/prod-clay-cooking-pot.jpg",
    "Clay Storage Pot":            "products/prod-clay-storage-pot.jpg",
    "Handi Pot":                   "products/prod-handi-pot.jpg",
    "Traditional Clay Bottle":     "products/prod-trad-clay-bottle.jpg",
    "Fridge Water Bottle":         "products/prod-fridge-bottle.jpg",
    "Narrow-Neck Clay Bottle":     "products/prod-narrow-bottle.jpg",
    "Handmade Terracotta Bottle":  "products/prod-terracotta-bottle.jpg",
    "Matka Water Bottle":          "products/prod-matka-bottle.jpg",
    "Clay Bowl":                   "products/prod-clay-bowl.jpg",
    "Clay Plate":                  "products/prod-clay-plate.jpg",
    "Clay Cup":                    "products/prod-clay-cup.jpg",
    "Clay Serving Dish":           "products/prod-clay-serving-dish.jpg",
    "Clay Kadai":                  "products/prod-clay-kadai.jpg",
    "Decorative Clay Showpiece":   "products/prod-showpiece.jpg",
    "Terracotta Wall Hanging":     "products/prod-wall-hanging.jpg",
    "Clay Sculpture":              "products/prod-clay-sculpture.jpg",
    "Decorative Urli":             "products/prod-decorative-urli.jpg",
    "Handmade Clay Figurine":      "products/prod-clay-figurine.jpg",
    "Round Clay Planter":          "products/prod-round-planter.jpg",
    "Hanging Clay Pot":            "products/prod-hanging-pot.jpg",
    "Terracotta Flower Pot":       "products/prod-flower-pot.jpg",
    "Bonsai Pot":                  "products/prod-bonsai-pot.jpg",
    "Garden Pot Set":              "products/prod-garden-pot-set.jpg",
    "Traditional Clay Diya":       "products/prod-trad-diya.jpg",
    "Decorative Diya Set":         "products/prod-diya-set.jpg",
    "Terracotta Table Lamp":       "products/prod-table-lamp.jpg",
    "Clay Oil Lamp":               "products/prod-oil-lamp.jpg",
    "Festival Diya":               "products/prod-festival-diya.jpg",
    "Clay Dinner Plate":           "products/prod-dinner-plate.jpg",
    "Clay Dinner Set":             "products/prod-dinner-set.jpg",
    "Clay Mug":                    "products/prod-clay-mug.jpg",
    "Clay Soup Bowl":              "products/prod-soup-bowl.jpg",
    "Clay Serving Bowl":           "products/prod-serving-bowl.jpg",
    "Clay Ganesh Idol":            "products/prod-ganesh-idol.jpg",
    "Clay Agarbatti Stand":        "products/prod-agarbatti.jpg",
    "Clay Samai":                  "products/prod-samai.jpg",
    "Clay Kalash":                 "products/prod-kalash.jpg",
    "Clay Pooja Diya":             "products/prod-pooja-diya.jpg",
}

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row

# Update categories
cats = conn.execute("SELECT id, name FROM categories").fetchall()
for cat in cats:
    img = CATEGORY_IMAGES.get(cat["name"])
    if img:
        conn.execute("UPDATE categories SET image_file=? WHERE id=?", (img, cat["id"]))
        print(f"  CAT: {cat['name']} -> {img}")

# Update products
prods = conn.execute("SELECT id, name FROM products").fetchall()
for prod in prods:
    img = PRODUCT_IMAGES.get(prod["name"])
    if img:
        conn.execute("UPDATE products SET image_url=? WHERE id=?", (img, prod["id"]))
        print(f"  PROD: {prod['name']} -> {img}")

conn.commit()
conn.close()
print("\nAll done!")
