"""Update every product's image_url to its unique catalogue SVG."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DB_ENGINE", "sqlite")
os.environ.setdefault("FLASK_ENV", "development")
from database.db import query_all, execute_query

MAP = {
    "Jaipur Terracotta Biryani Handi (2.5L)":        "catalogue/p-handi-biryani.svg",
    "Mehandi Decorative Clay Handi (1.5L)":           "catalogue/p-handi-mehandi.svg",
    "Punjabi Kadhai Style Clay Cooking Pot":          "catalogue/p-kadhai-cooking.svg",
    "Terracotta Dal-Cooking Handi with Lid (3L)":     "catalogue/p-dal-handi.svg",
    "Black Clay Curd-Setting Pot":                    "catalogue/p-black-curd-pot.svg",
    "Rustic Clay Biryani Deg (5L)":                   "catalogue/p-biryani-deg.svg",
    "Handpainted Blue Pottery Handi (1L)":            "catalogue/p-blue-pottery-handi.svg",
    "Mitti Chicken Handi (2L)":                       "catalogue/p-chicken-handi.svg",
    "Clay Soup Pot with Side Handles":                "catalogue/p-soup-pot.svg",
    "Traditional Kalash Shaped Puja Pot":             "catalogue/p-kalash-puja.svg",
    "Carved Rajasthani Cooling Matka (10L)":          "catalogue/p-matka-rajasthani.svg",
    "Handcrafted Earthen Table Surahi (2L)":          "catalogue/p-surahi-table.svg",
    "Compact Family Matka (5L)":                      "catalogue/p-matka-family.svg",
    "Community Ghara Water Pot (15L)":                "catalogue/p-ghara-community.svg",
    "Clay Water Cooler Jug with Tap":                 "catalogue/p-cooler-tap.svg",
    "Designer Painted Matka (7L)":                    "catalogue/p-matka-painted.svg",
    "Mini Table Matka (1.5L)":                        "catalogue/p-matka-mini.svg",
    "Storage Surahi with Lid (3L)":                   "catalogue/p-surahi-lid.svg",
    "Terracotta Fridge Bottle Set (2 Pieces)":        "catalogue/p-fridge-bottle.svg",
    "Antique Finish Water Ghada (12L)":               "catalogue/p-ghada-antique.svg",
    "Heritage Carved Terracotta Diya Set (Pack of 5)":"catalogue/p-diya-carved-set.svg",
    "Single Long-Wick Diya":                          "catalogue/p-diya-single.svg",
    "Lotus Shaped Clay Diya":                         "catalogue/p-diya-lotus.svg",
    "Hanging Clay Lantern Diya":                      "catalogue/p-diya-lantern.svg",
    "Ashta Lakshmi Diya Set (8 Pieces)":              "catalogue/p-diya-lakshmi.svg",
    "Kandeel Clay Lamp with Stand":                   "catalogue/p-diya-kandeel.svg",
    "Akhand Jyot Deepak":                             "catalogue/p-diya-akhand.svg",
    "Terracotta Tea-Light Holders (Set of 4)":        "catalogue/p-tealight-holders.svg",
    "Elephant Motif Diya Pair":                       "catalogue/p-diya-elephant.svg",
    "Chandigarh Dome Clay Lamp":                      "catalogue/p-diya-dome.svg",
    "Artisan Clay Kulhad Tea Cup Set (Set of 6)":     "catalogue/p-kulhad-set.svg",
    "Traditional Dahi Handi & Clay Tawa Combo":       "catalogue/p-dahi-tawa-combo.svg",
    "Clay Cooking Tawa (10 Inch)":                    "catalogue/p-tawa-roti.svg",
    "Terracotta Serving Bowl Set (4 Pieces)":         "catalogue/p-serving-bowl.svg",
    "Clay Casserole Hot Pot":                         "catalogue/p-casserole.svg",
    "Mitti Chai Kettle":                              "catalogue/p-chai-kettle.svg",
    "Clay Idli Steamer Plates (Set of 2)":            "catalogue/p-idli-steamer.svg",
    "Terracotta Glass Set (6 Pieces)":                "catalogue/p-terracotta-glass.svg",
    "Clay Spice Boxes (Set of 2)":                    "catalogue/p-spice-box.svg",
    "Clay Roti Warmer Pot":                           "catalogue/p-roti-warmer.svg",
    "Kumharwada Rustic Terracotta Table Vase":        "catalogue/p-vase-table.svg",
    "Terracotta Planter (Medium)":                    "catalogue/p-planter-medium.svg",
    "Wall Hanging Clay Art Panel":                    "catalogue/p-wall-art-panel.svg",
    "Set of 3 Mini Display Vases":                    "catalogue/p-mini-vases.svg",
    "Terracotta Wind Chime":                          "catalogue/p-wind-chime.svg",
    "Clay Candle Stand Pair":                         "catalogue/p-candle-stand.svg",
    "Handpainted Planters (Set of 2)":                "catalogue/p-planter-painted.svg",
    "Terracotta Table Fountain":                      "catalogue/p-table-fountain.svg",
    "Rustic Clay Urli Bowl":                          "catalogue/p-urli-bowl.svg",
    "Clay Photo Frame (A4)":                          "catalogue/p-photo-frame.svg",
    "Panchmukhi Temple Clay Oil Lamp":                "catalogue/p-panchmukhi-lamp.svg",
    "Kumhar Wheel-Thrown Dhaga Pot":                  "catalogue/p-dhaga-pot.svg",
    "Heritage Storage Doli Jar":                      "catalogue/p-doli-jar.svg",
    "Handmade Clay Gullak (Piggy Bank)":              "catalogue/p-gullak.svg",
    "Traditional Sakda Pot":                          "catalogue/p-sakda-pot.svg",
    "Village Style Chulah Miniature":                 "catalogue/p-chulah.svg",
    "Wedding Kalash Set (2 Pieces)":                  "catalogue/p-kalash-wedding.svg",
    "Clay Nativity Art Set":                          "catalogue/p-nativity-art.svg",
    "Long Neck Martaban Jar":                         "catalogue/p-martaban-jar.svg",
    "Ritual Havan Kund":                              "catalogue/p-havan-kund.svg",
}

rows = query_all("SELECT id, name FROM products")
updated = skipped = 0
for row in rows:
    img = MAP.get(row["name"])
    if img:
        execute_query("UPDATE products SET image_url = %s WHERE id = %s", (img, row["id"]))
        updated += 1
    else:
        skipped += 1
print(f"Updated {updated}, skipped {skipped}")
