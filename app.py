"""Fretlot — small Flask site for a self-hosted EPN property.

Run:
    python3 -m venv .venv
    .venv/bin/pip install flask
    .venv/bin/python app.py

Then open http://127.0.0.1:5000
Replace EBAY_CAMPID and AMAZON_TAG before you send real traffic.
"""

from __future__ import annotations

import os
from urllib.parse import urlencode

from flask import Flask, abort, request
from jinja2 import DictLoader, Environment

EBAY_CAMPID = ""  # paste your eBay Partner Network campaign id
AMAZON_TAG = ""  # paste your Amazon Associates tag, like fretlot-21

# Reference photos of the model. These are not the seller's auction photos.
PHOTOS = {
    "tele-mex": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/05/Fender_Telecaster_American_Vintage_1952_transparent.png/640px-Fender_Telecaster_American_Vintage_1952_transparent.png",
    "strat-62": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/63/Fender_Stratocaster_004-2.jpg/640px-Fender_Stratocaster_004-2.jpg",
    "yamaha-fg": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0a/Yamaha_FG-365SII_Acoustic_Guitar.jpg/640px-Yamaha_FG-365SII_Acoustic_Guitar.jpg",
    "blues-junior": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/56/Fender_blues_junior_blonde.jpg/640px-Fender_blues_junior_blonde.jpg",
    "sg-special": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/29/Gibson_SG_Standard_%281984%29.jpg/640px-Gibson_SG_Standard_%281984%29.jpg",
    "lp-studio": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1c/Full_front_R9_Les_Paul.jpg/640px-Full_front_R9_Les_Paul.jpg",
    "jazz-bass": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/51/Fender_Jazz_Bass.jpg/640px-Fender_Jazz_Bass.jpg",
    "d18": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/ce/Martin_D-28.jpg/640px-Martin_D-28.jpg",
    "deluxe": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/04/DlxReverbFront.jpg/640px-DlxReverbFront.jpg",
    "nord": "https://upload.wikimedia.org/wikipedia/commons/4/41/Nord_Electro2_61keys.jpg",
}

LISTINGS = [
    {"id": "tele-mex", "title": "Fender Player Telecaster, Butterscotch Blonde", "brand": "Fender", "kind": "Electric", "price": 360, "bids": 21, "ends": "18m", "condition": "Used — good", "ships": "Glasgow", "note": "One replaced tuner. Neck is straight.", "query": "Fender Player Telecaster Butterscotch Blonde"},
    {"id": "strat-62", "title": "Fender American Vintage II 1961 Stratocaster, Fiesta Red", "brand": "Fender", "kind": "Electric", "price": 1290, "bids": 14, "ends": "47m", "condition": "Used — excellent", "ships": "Manchester", "note": "Original case. Small buckle rash on the back.", "query": "Fender American Vintage II 1961 Stratocaster Fiesta Red"},
    {"id": "yamaha-fg", "title": "Yamaha FG800 acoustic, natural", "brand": "Yamaha", "kind": "Acoustic", "price": 75, "bids": 16, "ends": "33m", "condition": "Used — good", "ships": "Cardiff", "note": "Solid starter dreadnought. Action is a little high.", "query": "Yamaha FG800 acoustic"},
    {"id": "blues-junior", "title": "Fender Blues Junior IV, Tweed", "brand": "Fender", "kind": "Amp", "price": 320, "bids": 13, "ends": "1h 2m", "condition": "Used — good", "ships": "Sheffield", "note": "Small gig amp. Tolex has corner scuffs.", "query": "Fender Blues Junior IV Tweed"},
    {"id": "sg-special", "title": "Epiphone SG Special, Vintage Cherry", "brand": "Epiphone", "kind": "Electric", "price": 170, "bids": 11, "ends": "1h 16m", "condition": "Used — good", "ships": "Leeds", "note": "Lightweight. Check the headstock joint in the photos.", "query": "Epiphone SG Special Vintage Cherry"},
    {"id": "lp-studio", "title": "Gibson Les Paul Studio, Wine Red, 2019", "brand": "Gibson", "kind": "Electric", "price": 690, "bids": 9, "ends": "2h 5m", "condition": "Used — very good", "ships": "Bristol", "note": "Frets have life left. Setup receipt included.", "query": "Gibson Les Paul Studio Wine Red 2019"},
    {"id": "jazz-bass", "title": "Fender Player Jazz Bass, Polar White", "brand": "Fender", "kind": "Bass", "price": 420, "bids": 12, "ends": "2h 35m", "condition": "Used — very good", "ships": "London", "note": "Four-string. No mods.", "query": "Fender Player Jazz Bass Polar White"},
    {"id": "d18", "title": "Martin D-18, 2016, with hardshell case", "brand": "Martin", "kind": "Acoustic", "price": 1650, "bids": 6, "ends": "14h", "condition": "Used — excellent", "ships": "York", "note": "No cracks. Humidified storage claimed.", "query": "Martin D-18 2016"},
    {"id": "deluxe", "title": "Fender ’65 Deluxe Reverb reissue, 2014", "brand": "Fender", "kind": "Amp", "price": 920, "bids": 10, "ends": "3h 30m", "condition": "Used — very good", "ships": "Liverpool", "note": "All-tube. Tubes swapped last year.", "query": "Fender 65 Deluxe Reverb reissue 2014"},
    {"id": "nord", "title": "Nord Electro 6D, 61-key", "brand": "Nord", "kind": "Keys", "price": 1150, "bids": 7, "ends": "7h", "condition": "Used — very good", "ships": "Cambridge", "note": "Soft case only.", "query": "Nord Electro 6D 61"},
]

GUIDES = [
    {
        "slug": "read-a-guitar-auction",
        "title": "How to read a used electric guitar auction",
        "dek": "Photos, the title, and bid history beat the seller’s adjectives.",
        "body": [
            "A pretty body does not save a twisted neck. Look for a straight-on fretboard shot and a side shot that shows relief. If those photos are missing, ask before you bid.",
            "“American,” “Made in Mexico,” “Squier,” and “partscaster” are different instruments. If the title says modified, find out which parts changed.",
            "Set a ceiling before the last ten minutes. Add postage, a setup, and any missing case.",
        ],
    },
    {
        "slug": "vintage-amp-checks",
        "title": "What to check on a used tube amp",
        "dek": "“Powers on” is not a clean bill of health.",
        "body": [
            "Ask whether the seller played it at volume. A scratchy pot belongs in the price.",
            "Corner scuffs are cosmetic. A rattling speaker is not. Prefer a short clip if there is no audio.",
            "Tubes and speakers dislike parcel handling. Double-boxing, or local pickup, belongs in your max bid.",
        ],
    },
    {
        "slug": "bid-without-overpaying",
        "title": "Bidding without overpaying",
        "dek": "Ending soon is a filter, not a reason to raise your number.",
        "body": [
            "Search sold listings for the same model and condition. Your ceiling is that number minus postage and visible work.",
            "Ignore the opening bid. A £0.99 start with 20 bids is not a deal until you see where it sits.",
            "If the current bid is already above recent sold prices, let it go. Another Tele ends tomorrow.",
        ],
    },
]

ACCESSORIES = [
    ("Elixir electric strings", "Elixir nanoweb electric guitar strings"),
    ("Clip-on tuner", "clip on guitar tuner"),
    ("Instrument cable", "instrument cable 3m"),
    ("Padded gig bag", "electric guitar gig bag padded"),
    ("Guitar setup tool kit", "guitar setup tool kit"),
    ("Humidifier for acoustics", "acoustic guitar humidifier"),
]

LAYOUT = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ title }} · Fretlot</title>
  <style>
    :root { color-scheme: dark; --bg:#14110e; --surface:#221c17; --fg:#f6f1e8; --muted:#b3a496; --line:#3a3129; --copper:#e07a3d; --ink:#1a100a; --brass:#d4b483; }
    * { box-sizing: border-box; }
    body { margin:0; font: 17px/1.5 Figtree, ui-sans-serif, system-ui, sans-serif; background:var(--bg); color:var(--fg); }
    a { color: inherit; }
    header, footer, .wrap { max-width: 1040px; margin: 0 auto; padding: 16px 20px; }
    header { display:flex; gap:16px; align-items:center; }
    nav a { color: var(--muted); text-decoration:none; margin-right: 14px; }
    .banner { background:#221c17; color:var(--muted); border-block: 1px solid var(--line); }
    h1 { font-family: Fraunces, Georgia, serif; font-size: clamp(2.4rem, 5vw, 3.6rem); line-height: 1.05; font-weight: 560; margin: 0.2em 0; }
    .grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; }
    article, .card { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 16px; display:block; text-decoration:none; }
    .photo { width: calc(100% + 32px); margin: -16px -16px 12px; aspect-ratio: 4 / 3; object-fit: contain; border-radius: 16px 16px 0 0; background: #f6f1e8; display: block; }
    .kicker { letter-spacing: .14em; text-transform: uppercase; color: var(--brass); font-size: 12px; }
    .price { font-family: Fraunces, Georgia, serif; font-size: 2rem; margin: 8px 0 0; }
    .btn { display:inline-flex; align-items:center; justify-content:center; height: 44px; padding: 0 16px; border-radius: 999px; background: var(--copper); color: var(--ink); font-weight: 700; text-decoration: none; border: 0; }
    .muted { color: var(--muted); }
    form { display:flex; gap: 8px; flex-wrap: wrap; margin: 18px 0; }
    input, select { background:#2c241e; color:var(--fg); border:1px solid var(--line); border-radius: 999px; height: 44px; padding: 0 14px; }
    input { flex: 1; min-width: 180px; }
  </style>
</head>
<body>
  <header>
    <a href="/" style="font-family:Fraunces,Georgia,serif;font-size:1.4rem;text-decoration:none">Fretlot</a>
    <nav>
      <a href="/">Auctions</a>
      <a href="/guides">Guides</a>
      <a href="/about">About</a>
      <a href="/privacy">Disclosure</a>
    </nav>
  </header>
  <div class="banner"><div class="wrap">Affiliate project. Demo listings until an eBay Partner Network campaign id is set in app.py. Buttons open eBay and Amazon.</div></div>
  <div class="wrap">
    {{ body | safe }}
  </div>
  <footer class="muted">Fretlot · used instruments, ending soon.</footer>
</body>
</html>
"""

HOME = """
<p class="kicker">Musical instruments</p>
<h1>The lot board for used guitars.</h1>
<p class="muted">UK auctions only. Prices are in pounds. Filter the lot, then open the matching eBay UK search.</p>
<form method="get">
  <input name="q" value="{{ q }}" placeholder="Search model or brand">
  <select name="kind">
    <option value="">All types</option>
    {% for kind in kinds %}
      <option value="{{ kind }}" {% if kind == selected %}selected{% endif %}>{{ kind }}</option>
    {% endfor %}
  </select>
  <button class="btn" type="submit">Filter</button>
</form>
<div class="grid">
  {% for item in rows %}
  <article>
    {% if item.image %}<img class="photo" src="{{ item.image }}" alt="{{ item.title }}">{% endif %}
    <p class="kicker">{{ item.kind }} · {{ item.brand }}</p>
    <h2>{{ item.title }}</h2>
    <p class="muted">{{ item.condition }} · {{ item.ships }}, UK</p>
    <p class="muted">{{ item.note }}</p>
    <p class="muted">Model photo. The seller’s photos are on eBay.</p>
    <p class="price">£{{ "{:,}".format(item.price) }}</p>
    <p class="muted">{{ item.bids }} bids · {{ item.ends }} left</p>
    <p><a class="btn" href="{{ item.href }}" rel="sponsored noreferrer">Open eBay UK auctions</a></p>
  </article>
  {% endfor %}
  {% if not rows %}<p>Nothing in this lot. Clear the search.</p>{% endif %}
</div>
<h2>After the hammer</h2>
<div class="grid">
  {% for name, href in accessories %}
    <a class="card" href="{{ href }}" rel="sponsored noreferrer">{{ name }}</a>
  {% endfor %}
</div>
"""

GUIDE_INDEX = """
<h1>Guides</h1>
{% for guide in guides %}
  <p><a href="/guides/{{ guide.slug }}">{{ guide.title }}</a><br><span class="muted">{{ guide.dek }}</span></p>
{% endfor %}
"""

GUIDE_PAGE = """
<p><a href="/guides">All guides</a></p>
<h1>{{ guide.title }}</h1>
<p class="muted">{{ guide.dek }}</p>
{% for paragraph in guide.body %}<p class="muted">{{ paragraph }}</p>{% endfor %}
"""

ABOUT = """
<h1>About Fretlot</h1>
<p class="muted">Fretlot is a UK affiliate site for used and vintage musical instruments. Auctions open on eBay UK, in pounds. Strings, tuners, and gig bags open on Amazon.co.uk.</p>
<p class="muted">EPN application line: “Fretlot is a comparison and deal site for used and vintage musical instruments. Visitors filter auctions that are ending soon, read buying guides, and click through to eBay to bid.”</p>
<p class="muted">Set EBAY_CAMPID and AMAZON_TAG at the top of app.py before sending traffic. The Amazon tag should end in -21.</p>
"""

PRIVACY = """
<h1>Privacy and disclosure</h1>
<p class="muted">If you buy after using a tracked Fretlot link, the site may earn a commission. You do not pay extra. This copy collects no accounts. Prices on the board are sample data until you connect a live feed.</p>
"""

app = Flask(__name__)
ENV = Environment(loader=DictLoader({
    "layout": LAYOUT,
    "home": HOME,
    "guides": GUIDE_INDEX,
    "guide": GUIDE_PAGE,
    "about": ABOUT,
    "privacy": PRIVACY,
}))


def ebay(query: str) -> str:
    params = {"_nkw": query, "LH_Auction": "1", "LH_PrefLoc": "1"}
    if EBAY_CAMPID:
        params["campid"] = EBAY_CAMPID
        params["mkcid"] = "1"
        params["mkrid"] = "710-53481-19255-0"
        params["siteid"] = "3"
        params["toolid"] = "10001"
    return "https://www.ebay.co.uk/sch/i.html?" + urlencode(params)


def amazon(query: str) -> str:
    params = {"k": query}
    if AMAZON_TAG:
        params["tag"] = AMAZON_TAG
    return "https://www.amazon.co.uk/s?" + urlencode(params)


def render(title: str, name: str, **context: object) -> str:
    body = ENV.get_template(name).render(**context)
    return ENV.get_template("layout").render(title=title, body=body)


@app.get("/")
def home():
    q = (request.args.get("q") or "").strip().lower()
    selected = request.args.get("kind") or ""
    rows = []
    for item in LISTINGS:
        if selected and item["kind"] != selected:
            continue
        blob = f"{item['title']} {item['brand']} {item['kind']}".lower()
        if q and q not in blob:
            continue
        rows.append({**item, "href": ebay(str(item["query"])), "image": PHOTOS.get(item["id"], "")})
    kinds = sorted({str(item["kind"]) for item in LISTINGS})
    accessories = [(name, amazon(query)) for name, query in ACCESSORIES]
    return render(
        "Auctions",
        "home",
        rows=rows,
        q=request.args.get("q") or "",
        kinds=kinds,
        selected=selected,
        accessories=accessories,
    )


@app.get("/guides")
def guide_index():
    return render("Guides", "guides", guides=GUIDES)


@app.get("/guides/<slug>")
def guide(slug: str):
    match = next((item for item in GUIDES if item["slug"] == slug), None)
    if not match:
        abort(404)
    return render(str(match["title"]), "guide", guide=match)


@app.get("/about")
def about():
    return render("About", "about")


@app.get("/privacy")
def privacy():
    return render("Privacy", "privacy")


if __name__ == "__main__":
    # Hosts such as Render set PORT. Local runs stay on 5000.
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
