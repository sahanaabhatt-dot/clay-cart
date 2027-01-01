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
    'Traditional Water Ghada': 'catalogue/antique-finish-water-ghada-12l.svg',
    'Family Cooling Matka': 'catalogue/carved-rajasthani-cooling-matka-10l.svg',
    'Terracotta Dal Handi': 'catalogue/terracotta-dal-cooking-handi-with-lid-3l.svg',
    'Clay Biryani Handi': 'catalogue/jaipur-terracotta-biryani-handi-2-5l.svg',
    'Clay Casserole Pot': 'catalogue/clay-casserole-hot-pot.svg',
    'Terracotta Fridge Bottle Set': 'catalogue/terracotta-fridge-bottle-set-2-pieces.svg',
    'Earthen Table Surahi': 'catalogue/handcrafted-earthen-table-surahi-2l.svg',
    'Storage Surahi with Lid': 'catalogue/storage-surahi-with-lid-3l.svg',
    'Mini Table Matka': 'catalogue/mini-table-matka-1-5l.svg',
    'Clay Water Cooler with Tap': 'catalogue/clay-water-cooler-jug-with-tap.svg',
    'Clay Cooking Tawa': 'catalogue/clay-cooking-tawa-10-inch.svg',
    'Clay Idli Steamer Plates': 'catalogue/clay-idli-steamer-plates-set-of-2.svg',
    'Clay Spice Box Set': 'catalogue/clay-spice-boxes-set-of-2.svg',
    'Clay Soup Pot': 'catalogue/clay-soup-pot-with-side-handles.svg',
    'Clay Chicken Handi': 'catalogue/mitti-chicken-handi-2l.svg',
    'Rustic Terracotta Urli': 'catalogue/rustic-clay-urli-bowl.svg',
    'Terracotta Table Vase': 'catalogue/kumharwada-rustic-terracotta-table-vase.svg',
    'Mini Display Vase Set': 'catalogue/set-of-3-mini-display-vases.svg',
    'Terracotta Wall Art Panel': 'catalogue/p-wall-art-panel.svg',
    'Terracotta Wind Chime': 'catalogue/terracotta-wind-chime.svg',
    'Medium Terracotta Planter': 'catalogue/terracotta-planter-medium.svg',
    'Handpainted Planter Set': 'catalogue/handpainted-planters-set-of-2.svg',
    'Dhaga Clay Pot': 'catalogue/kumhar-wheel-thrown-dhaga-pot.svg',
    'Mini Clay Planter': 'catalogue/p-planter-medium.svg',
    'Painted Terracotta Planter': 'catalogue/p-planter-painted.svg',
    'Carved Terracotta Diya Set': 'catalogue/heritage-carved-terracotta-diya-set-pack-of-5.svg',
    'Lotus Clay Diya': 'catalogue/lotus-shaped-clay-diya.svg',
    'Panchmukhi Clay Lamp': 'catalogue/panchmukhi-temple-clay-oil-lamp.svg',
    'Hanging Clay Lantern Diya': 'catalogue/hanging-clay-lantern-diya.svg',
    'Single Long-Wick Diya': 'catalogue/single-long-wick-diya.svg',
    'Kulhad Tea Cup Set': 'catalogue/artisan-clay-kulhad-tea-cup-set-set-of-6.svg',
    'Terracotta Glass Set': 'catalogue/terracotta-glass-set-6-pieces.svg',
    'Terracotta Serving Bowl Set': 'catalogue/terracotta-serving-bowl-set-4-pieces.svg',
    'Clay Roti Warmer': 'catalogue/clay-roti-warmer-pot.svg',
    'Black Clay Curd Pot': 'catalogue/black-clay-curd-setting-pot.svg',
    'Traditional Clay Kalash': 'catalogue/traditional-kalash-shaped-puja-pot.svg',
    'Wedding Kalash Set': 'catalogue/wedding-kalash-set-2-pieces.svg',
    'Akhand Jyot Deepak': 'catalogue/akhand-jyot-deepak.svg',
    'Elephant Motif Diya Pair': 'catalogue/elephant-motif-diya-pair.svg',
    'Clay Havan Kund': 'catalogue/p-havan-kund.svg',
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
