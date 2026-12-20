"""
Download distinct free pottery images using Unsplash API.
Requires a free Unsplash API access key.

Steps to get a free key (takes 2 minutes):
1. Go to https://unsplash.com/developers
2. Click "Register as a developer"
3. Create a new application (name: "Clay Cart Dev")
4. Copy the "Access Key"
5. Set it below: ACCESS_KEY = "your_key_here"

Then run: python database/download_images.py
"""
import os, sys, urllib.request, urllib.parse, json, ssl, time

ACCESS_KEY = ""   # <-- paste your Unsplash Access Key here

DEST = os.path.join(os.path.dirname(__file__), "..", "static", "images")

# (filename, search_query) — will search Unsplash and pick the best match
PRODUCTS = [
    # Clay Pots
    ("p-handi-biryani.jpg",      "terracotta cooking handi clay pot"),
    ("p-handi-mehandi.jpg",      "decorative clay handi pottery"),
    ("p-kadhai-cooking.jpg",     "clay kadhai earthen cooking vessel"),
    ("p-dal-handi.jpg",          "clay pot with lid terracotta"),
    ("p-black-curd-pot.jpg",     "black clay earthen pot"),
    ("p-biryani-deg.jpg",        "large clay cooking pot earthen"),
    ("p-blue-pottery-handi.jpg", "blue pottery ceramic handpainted"),
    ("p-chicken-handi.jpg",      "clay handi earthenware cooking"),
    ("p-soup-pot.jpg",           "clay pot handles terracotta vessel"),
    ("p-kalash-puja.jpg",        "kalash clay pot ceremonial"),

    # Water Pots
    ("p-matka-rajasthani.jpg",   "terracotta water pot matka"),
    ("p-surahi-table.jpg",       "clay surahi water jug terracotta"),
    ("p-matka-family.jpg",       "earthen water pot cooling"),
    ("p-ghara-community.jpg",    "large clay water storage pot"),
    ("p-cooler-tap.jpg",         "clay water dispenser terracotta"),
    ("p-matka-painted.jpg",      "painted clay matka decorative"),
    ("p-matka-mini.jpg",         "small terracotta water pot"),
    ("p-surahi-lid.jpg",         "clay surahi with lid pottery"),
    ("p-fridge-bottle.jpg",      "terracotta clay bottle water"),
    ("p-ghada-antique.jpg",      "antique clay water vessel"),

    # Earthen Lamps
    ("p-diya-carved-set.jpg",    "diwali diya set clay lamps"),
    ("p-diya-single.jpg",        "single clay diya oil lamp"),
    ("p-diya-lotus.jpg",         "lotus shaped clay diya"),
    ("p-diya-lantern.jpg",       "clay lantern hanging lamp"),
    ("p-diya-lakshmi.jpg",       "diwali oil lamps festival"),
    ("p-diya-kandeel.jpg",       "clay kandeel standing lamp"),
    ("p-diya-akhand.jpg",        "deep clay diya earthen lamp"),
    ("p-tealight-holders.jpg",   "terracotta tealight candle holder"),
    ("p-diya-elephant.jpg",      "elephant motif clay diya"),
    ("p-diya-dome.jpg",          "dome clay lamp glowing"),

    # Kitchenware
    ("p-kulhad-set.jpg",         "kulhad tea cup clay set"),
    ("p-dahi-tawa-combo.jpg",    "clay tawa dahi handi set"),
    ("p-tawa-roti.jpg",          "clay tawa roti cooking"),
    ("p-serving-bowl.jpg",       "terracotta serving bowl set"),
    ("p-casserole.jpg",          "clay casserole pot lid"),
    ("p-chai-kettle.jpg",        "clay chai kettle teapot"),
    ("p-idli-steamer.jpg",       "clay steamer idli plates"),
    ("p-terracotta-glass.jpg",   "terracotta drinking glass cup"),
    ("p-spice-box.jpg",          "clay spice box masala container"),
    ("p-roti-warmer.jpg",        "clay roti warmer dome pot"),

    # Decorative
    ("p-vase-table.jpg",         "terracotta vase table decor"),
    ("p-planter-medium.jpg",     "clay planter pot plant"),
    ("p-wall-art-panel.jpg",     "terracotta wall art panel"),
    ("p-mini-vases.jpg",         "small clay vases set decor"),
    ("p-wind-chime.jpg",         "clay wind chime garden"),
    ("p-candle-stand.jpg",       "clay candle stand holder"),
    ("p-planter-painted.jpg",    "painted terracotta planter"),
    ("p-table-fountain.jpg",     "clay water fountain"),
    ("p-urli-bowl.jpg",          "urli clay bowl flowers"),
    ("p-photo-frame.jpg",        "clay photo frame textured"),

    # Traditional
    ("p-panchmukhi-lamp.jpg",    "five wick clay oil lamp temple"),
    ("p-dhaga-pot.jpg",          "wheel thrown clay pottery"),
    ("p-doli-jar.jpg",           "clay storage jar traditional"),
    ("p-gullak.jpg",             "clay piggy bank gullak"),
    ("p-sakda-pot.jpg",          "traditional clay storage vessel"),
    ("p-chulah.jpg",             "clay chulah cooking stove"),
    ("p-kalash-wedding.jpg",     "wedding kalash clay pair"),
    ("p-nativity-art.jpg",       "clay art figurine traditional"),
    ("p-martaban-jar.jpg",       "clay jar narrow neck ferment"),
    ("p-havan-kund.jpg",         "clay havan kund ritual"),
]


def search_unsplash(query, access_key):
    q = urllib.parse.urlencode({"query": query, "per_page": "1", "orientation": "squarish"})
    url = f"https://api.unsplash.com/search/photos?{q}"
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"Authorization": f"Client-ID {access_key}"})
    with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
        data = json.loads(r.read())
    results = data.get("results", [])
    if not results:
        return None
    return results[0]["urls"]["regular"]


def download_url(url, dest_path):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": "ClayCartApp/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
        data = r.read()
    with open(dest_path, "wb") as f:
        f.write(data)
    return len(data)


def is_valid_jpg(path):
    if not os.path.exists(path) or os.path.getsize(path) < 5000:
        return False
    with open(path, "rb") as f:
        return f.read(2) == b'\xff\xd8'


if __name__ == "__main__":
    if not ACCESS_KEY:
        print("ERROR: Please set ACCESS_KEY in this file.")
        print("Get a free key at: https://unsplash.com/developers")
        sys.exit(1)

    os.makedirs(DEST, exist_ok=True)
    ok = fail = skip = 0

    for fname, query in PRODUCTS:
        dest = os.path.join(DEST, fname)
        if is_valid_jpg(dest):
            print(f"  SKIP  {fname}")
            skip += 1
            continue
        try:
            img_url = search_unsplash(query, ACCESS_KEY)
            if not img_url:
                print(f"  NORES {fname}  (no results for: {query})")
                fail += 1
                continue
            size = download_url(img_url, dest)
            if is_valid_jpg(dest):
                print(f"  OK    {fname}  ({size:,} bytes)")
                ok += 1
            else:
                os.remove(dest)
                print(f"  FAIL  {fname}  (not valid JPEG)")
                fail += 1
        except Exception as e:
            print(f"  ERR   {fname}  {e}")
            fail += 1
        time.sleep(0.5)   # respect Unsplash rate limit (50 req/hr on demo)

    print(f"\nDone — OK:{ok}  skipped:{skip}  failed:{fail}")
