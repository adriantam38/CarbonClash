"""
cards_data.py – All card and topic data for Carbon Clash
=========================================================
Edit this file to add, remove, or change cards and topics.
The server imports ALL_CARDS and TOPICS from here.

Card format:  (id, description, co2_grams, category)
Categories:   Digital | Home | Food | Transport | Goods
"""

import os

# ── Category display colours (CSS hex) ───────────────────────────────────────
CAT_COLORS = {
    "Digital":   "#1a4fa0",
    "Home":      "#7a5500",
    "Food":      "#145e2a",
    "Transport": "#8c1515",
    "Goods":     "#5c1a82",
}

# ── Raw card definitions ──────────────────────────────────────────────────────
#   ( id,  description,                          co2_grams,   category   )
_RAW_CARDS = [
    ("01", "5 min web browsing - laptop",              8.2,   "Digital"  ),
    ("02", "5 min web browsing - smartphone",          5.6,   "Digital"  ),
    ("03", "Short email phone to phone",               0.2,   "Digital"  ),
    ("04", "Ironing a crumpled shirt",                40.0,   "Home"     ),
    ("05", "Apple from the garden",                    0.0,   "Food"     ),
    ("06", "Boil 1L water - gas saucepan",           115.0,   "Home"     ),
    ("07", "Fly economy LHR-HKG return",         3500000.0,   "Transport"),
    ("08", "Apple - out-of-season, frozen",          290.0,   "Food"     ),
    ("09", "Short email laptop to laptop",             0.3,   "Digital"  ),
    ("10", "Fly business class LHR-HKG",         10000000.0,  "Transport"),
    ("11", "Recycled paperback book",               400.0,   "Goods"    ),
    ("12", "1 litre oat milk",                      900.0,   "Food"     ),
    ("13", "1 litre soya milk",                     970.0,   "Food"     ),
    ("14", "1 litre UK cow's milk",                2000.0,   "Food"     ),
    ("15", "Apple - local & seasonal",               32.0,   "Food"     ),
    ("16", "Apple - shipped & seasonal",             80.0,   "Food"     ),
    ("17", "Regular paperback book",               1000.0,   "Goods"    ),
    ("18", "100g carrots - shipped in Europe",       90.0,   "Food"     ),
    ("19", "Laundry 30°C - line dried",             330.0,   "Home"     ),
    ("20", "Electric delivery van",                 150.0,   "Transport"),
    ("21", "Diesel delivery van",                   450.0,   "Transport"),
    ("22", "Laundry 60°C - line dried",             590.0,   "Home"     ),
    ("23", "Laundry - washer dryer",               2100.0,   "Home"     ),
    ("24", "3 min shower - gas boiler",              55.0,   "Home"     ),
    ("25", "1 kg rubbish to landfill",              590.0,   "Home"     ),
    ("26", "15 min electric power shower",         1000.0,   "Home"     ),
    ("27", "Laundry 40°C - line dried",             540.0,   "Home"     ),
    ("28", "Boil 1L water - electric kettle",        40.0,   "Home"     ),
    ("29", "10\" pizza - mighty veg",              1000.0,   "Food"     ),
    ("30", "800g loaf - transported by road",      1000.0,   "Food"     ),
    ("31", "Bottle of wine - shipped from AUS",    1400.0,   "Food"     ),
    ("32", "800g loaf - local & nearby",            630.0,   "Food"     ),
    ("33", "10\" pizza - pepperoni & cheese",      2200.0,   "Food"     ),
    ("34", "200g mackerel - caught locally",        480.0,   "Food"     ),
    ("35", "Fly premium economy LHR-HKG",       5500000.0,   "Transport"),
    ("36", "100g carrots - local & in season",       28.0,   "Food"     ),
]

# ── Battle topics ─────────────────────────────────────────────────────────────
#   Each topic groups card IDs that share a real-world theme.
#   The prompt is shown to players during the picking phase.
TOPICS = [
    {
        "name":   "Apple",
        "ids":    ["05", "08", "15", "16"],
        "prompt": "Which apple has the lowest carbon footprint?",
    },
    {
        "name":   "Web browsing",
        "ids":    ["01", "02"],
        "prompt": "Which device uses less energy to browse the web?",
    },
    {
        "name":   "Email",
        "ids":    ["03", "09"],
        "prompt": "Which email has a smaller carbon footprint?",
    },
    {
        "name":   "Boiling water",
        "ids":    ["06", "28"],
        "prompt": "Which method of boiling water is greener?",
    },
    {
        "name":   "Flying",
        "ids":    ["07", "10", "35"],
        "prompt": "Which flight class emits the least CO₂?",
    },
    {
        "name":   "Book",
        "ids":    ["11", "17"],
        "prompt": "Which book has a lower carbon footprint?",
    },
    {
        "name":   "Milk",
        "ids":    ["12", "13", "14"],
        "prompt": "Which milk has the smallest carbon footprint?",
    },
    {
        "name":   "Carrots",
        "ids":    ["18", "36"],
        "prompt": "Which carrots are greener to produce?",
    },
    {
        "name":   "Laundry",
        "ids":    ["19", "22", "23", "27"],
        "prompt": "Which laundry method is the most eco-friendly?",
    },
    {
        "name":   "Delivery van",
        "ids":    ["20", "21"],
        "prompt": "Which delivery van is better for the planet?",
    },
    {
        "name":   "Shower",
        "ids":    ["24", "26"],
        "prompt": "Which shower has a lower carbon footprint?",
    },
    {
        "name":   "Pizza",
        "ids":    ["29", "33"],
        "prompt": "Which pizza is the greener choice?",
    },
    {
        "name":   "Bread",
        "ids":    ["30", "32"],
        "prompt": "Which loaf of bread has a lower carbon footprint?",
    },
]

# ── Build ALL_CARDS dict (called by server.py after IMAGE_DIR is known) ───────
IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")

def _fmt_co2(g):
    """Format a CO₂ gram value into a human-readable string."""
    if g >= 1_000_000:
        return f"{g / 1_000_000:.1f} t"
    if g >= 1_000:
        return f"{g / 1_000:.1f} kg"
    if g == int(g):
        return f"{int(g)} g"
    return f"{g:.1f} g"


def build_cards(image_dir: str) -> dict:
    """
    Return the ALL_CARDS dict with image URLs resolved against image_dir.
    Call this once at server startup after IMAGE_DIR is known.
    """
    def _img_url(cid):
        for ext in IMG_EXTS:
            if os.path.isfile(os.path.join(image_dir, cid + ext)):
                return f"/assets/images/{cid}{ext}"
        return None

    return {
        row[0]: {
            "id":      row[0],
            "desc":    row[1],
            "co2_g":   row[2],
            "co2_str": _fmt_co2(row[2]),
            "cat":     row[3],
            "color":   CAT_COLORS[row[3]],
            "img":     _img_url(row[0]),
        }
        for row in _RAW_CARDS
    }