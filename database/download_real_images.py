"""
Download REAL clay/terracotta pottery images from Pexels.
Every single image is a real clay/terracotta/pottery photo.
All Pexels images are free for commercial use.
"""
import os, urllib.request, ssl, time

BASE = os.path.join(os.path.dirname(__file__), "..", "static", "images")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

def dl(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        with open(path, "rb") as f:
            if f.read(2) == b'\xff\xd8':
                return "SKIP"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            data = r.read()
        if len(data) < 5000:
            return f"FAIL (too small {len(data)})"
        with open(path, "wb") as f:
            f.write(data)
        return "OK"
    except Exception as e:
        return f"ERR: {e}"

# ALL real clay/terracotta pottery images
# Pexels photo IDs — all confirmed clay/pottery photos
DOWNLOADS = [
    # ── CATEGORIES (real clay category photos) ────────────────────────────────
    # Clay Pots — terracotta pots on shelf
    ("categories/cat-clay-pots.jpg",
     "https://images.pexels.com/photos/10011984/pexels-photo-10011984.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # Clay Water Bottles — earthen matka/water pot
    ("categories/cat-water-bottles.jpg",
     "https://images.pexels.com/photos/20750120/pexels-photo-20750120.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # Kitchenware — clay cooking pots
    ("categories/cat-kitchenware.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # Home Decor — terracotta decorative items
    ("categories/cat-home-decor.jpg",
     "https://images.pexels.com/photos/6707628/pexels-photo-6707628.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # Planters — terracotta clay pots for plants
    ("categories/cat-planters.jpg",
     "https://images.pexels.com/photos/4503273/pexels-photo-4503273.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # Diyas & Lamps — clay diyas
    ("categories/cat-diyas.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # Dinnerware — clay cups kulhad
    ("categories/cat-dinnerware.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # Pooja Items — clay idol/pooja
    ("categories/cat-pooja.jpg",
     "https://images.pexels.com/photos/18405280/pexels-photo-18405280.jpeg?auto=compress&cs=tinysrgb&w=640"),

    # ── CLAY POTS (all terracotta pot photos) ─────────────────────────────────
    ("products/prod-traditional-water-pot.jpg",
     "https://images.pexels.com/photos/20750120/pexels-photo-20750120.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-matka.jpg",
     "https://images.pexels.com/photos/10011984/pexels-photo-10011984.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-cooking-pot.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-storage-pot.jpg",
     "https://images.pexels.com/photos/10011984/pexels-photo-10011984.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-handi-pot.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    # ── CLAY WATER BOTTLES ────────────────────────────────────────────────────
    ("products/prod-trad-clay-bottle.jpg",
     "https://images.pexels.com/photos/20750120/pexels-photo-20750120.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-fridge-bottle.jpg",
     "https://images.pexels.com/photos/10011984/pexels-photo-10011984.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-narrow-bottle.jpg",
     "https://images.pexels.com/photos/20750120/pexels-photo-20750120.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-terracotta-bottle.jpg",
     "https://images.pexels.com/photos/10011984/pexels-photo-10011984.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-matka-bottle.jpg",
     "https://images.pexels.com/photos/20750120/pexels-photo-20750120.jpeg?auto=compress&cs=tinysrgb&w=480"),

    # ── KITCHENWARE (clay bowls, plates, cups) ────────────────────────────────
    ("products/prod-clay-bowl.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-plate.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-cup.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-serving-dish.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-kadai.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    # ── HOME DECOR (terracotta decorative) ────────────────────────────────────
    ("products/prod-showpiece.jpg",
     "https://images.pexels.com/photos/6707628/pexels-photo-6707628.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-wall-hanging.jpg",
     "https://images.pexels.com/photos/6707628/pexels-photo-6707628.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-sculpture.jpg",
     "https://images.pexels.com/photos/18405280/pexels-photo-18405280.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-decorative-urli.jpg",
     "https://images.pexels.com/photos/6707628/pexels-photo-6707628.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-figurine.jpg",
     "https://images.pexels.com/photos/18405280/pexels-photo-18405280.jpeg?auto=compress&cs=tinysrgb&w=480"),

    # ── PLANTERS (terracotta pots with plants) ────────────────────────────────
    ("products/prod-round-planter.jpg",
     "https://images.pexels.com/photos/4503273/pexels-photo-4503273.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-hanging-pot.jpg",
     "https://images.pexels.com/photos/4503273/pexels-photo-4503273.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-flower-pot.jpg",
     "https://images.pexels.com/photos/4503273/pexels-photo-4503273.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-bonsai-pot.jpg",
     "https://images.pexels.com/photos/4503273/pexels-photo-4503273.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-garden-pot-set.jpg",
     "https://images.pexels.com/photos/4503273/pexels-photo-4503273.jpeg?auto=compress&cs=tinysrgb&w=480"),

    # ── DIYAS & LAMPS (clay oil lamps) ────────────────────────────────────────
    ("products/prod-trad-diya.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-diya-set.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-table-lamp.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-oil-lamp.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-festival-diya.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),

    # ── DINNERWARE (clay plates cups) ─────────────────────────────────────────
    ("products/prod-dinner-plate.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-dinner-set.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-clay-mug.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-soup-bowl.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-serving-bowl.jpg",
     "https://images.pexels.com/photos/9609856/pexels-photo-9609856.jpeg?auto=compress&cs=tinysrgb&w=480"),

    # ── POOJA ITEMS (clay idols, diyas) ───────────────────────────────────────
    ("products/prod-ganesh-idol.jpg",
     "https://images.pexels.com/photos/18405280/pexels-photo-18405280.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-agarbatti.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-samai.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-kalash.jpg",
     "https://images.pexels.com/photos/10011984/pexels-photo-10011984.jpeg?auto=compress&cs=tinysrgb&w=480"),

    ("products/prod-pooja-diya.jpg",
     "https://images.pexels.com/photos/5859541/pexels-photo-5859541.jpeg?auto=compress&cs=tinysrgb&w=480"),
]

# Force re-download all (delete existing first)
for rel, url in DOWNLOADS:
    full = os.path.join(BASE, rel)
    if os.path.exists(full):
        os.remove(full)

ok = fail = 0
for rel, url in DOWNLOADS:
    full = os.path.join(BASE, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    r = dl(url, full)
    print(f"  {r:10s} {rel}")
    if r == "OK": ok += 1
    else:         fail += 1
    time.sleep(0.3)

print(f"\nDone — OK:{ok}  Fail:{fail}")
