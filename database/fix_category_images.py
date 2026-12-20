"""Fix category images to match their actual content."""
import os, sys, sqlite3

DB = os.path.join(os.path.dirname(__file__), "..", "database", "clay_cart_fallback.db")

CATEGORY_IMAGES = {
    "Clay Pots":              "handi.jpg",
    "Clay Water Bottles":     "bottle.jpg",
    "Kitchenware":            "kadai.jpg",
    "Home Decor":             "decorate.jpg",
    "Planters & Garden Pots": "garden.jpg",
    "Diyas & Lamps":          "diya.jpg",
    "Dinnerware":             "plate.jpg",
    "Pooja Items":            "ganesha1.jpg",
}

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
cats = conn.execute("SELECT id, name FROM categories").fetchall()
for cat in cats:
    img = CATEGORY_IMAGES.get(cat["name"])
    if img:
        conn.execute("UPDATE categories SET image_file = ? WHERE id = ?", (img, cat["id"]))
        print(f"  {cat['name']}  ->  {img}")
    else:
        print(f"  SKIP: {cat['name']}")
conn.commit()
conn.close()
print("Done!")
