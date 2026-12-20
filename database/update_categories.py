"""
Update category names and add new categories.
Run: python database/update_categories.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DB_ENGINE", "sqlite")
os.environ.setdefault("FLASK_ENV", "development")

from database.db import query_all, execute_query

# ── Step 1: Rename existing 6 categories ──────────────────────────────────────
RENAME = {
    "Clay Pots":         ("Clay Pots",       "Handcrafted terracotta handis, kadhais and cooking pots.", "prod-clay-handi.jpg"),
    "Water Pots":        ("Water Bottles",   "Natural cooling earthen matkas, surahis and water bottles.", "prod-water-matka.jpg"),
    "Earthen Lamps":     ("Diyas & Lamps",   "Traditional clay diyas, oil lamps and lanterns for festivals and daily puja.", "prod-earthen-diyas.jpg"),
    "Kitchenware":       ("Kitchenware",     "Clay tawas, kulhads, serving bowls and cooking essentials.", "prod-kitchenware.jpg"),
    "Decorative Items":  ("Home Decor",      "Artisan terracotta vases, urli bowls, wind chimes and wall panels.", "hero-pottery.jpg"),
    "Traditional Pottery":("Pooja Items",   "Heritage kalash, havan kund, panchmukhi lamps and ritual pottery.", "prod-earthen-diyas.jpg"),
}

cats = query_all("SELECT id, name FROM categories")
for cat in cats:
    if cat["name"] in RENAME:
        new_name, new_desc, new_img = RENAME[cat["name"]]
        execute_query(
            "UPDATE categories SET name=%s, description=%s, image_file=%s WHERE id=%s",
            (new_name, new_desc, new_img, cat["id"])
        )
        print(f"  Renamed: '{cat['name']}' → '{new_name}'")

# ── Step 2: Add 2 new categories if they don't exist ─────────────────────────
NEW_CATS = [
    ("Planters",   "Breathable terracotta planters for herbs, succulents and flowering plants.", "hero-pottery.jpg"),
    ("Dinnerware", "Clay plates, bowls, glasses and serving sets for eco-friendly dining.",       "prod-kitchenware.jpg"),
]

existing = {c["name"] for c in query_all("SELECT name FROM categories")}
for name, desc, img in NEW_CATS:
    if name not in existing:
        execute_query(
            "INSERT INTO categories (name, description, image_file) VALUES (%s, %s, %s)",
            (name, desc, img)
        )
        print(f"  Added:   '{name}'")
    else:
        print(f"  Exists:  '{name}' (skipped)")

# ── Step 3: Show final list ───────────────────────────────────────────────────
print("\nFinal categories:")
for c in query_all("SELECT id, name FROM categories ORDER BY id"):
    cnt = query_all("SELECT COUNT(*) AS n FROM products WHERE category_id=%s", (c["id"],))
    print(f"  [{c['id']}] {c['name']}  ({cnt[0]['n']} products)")
