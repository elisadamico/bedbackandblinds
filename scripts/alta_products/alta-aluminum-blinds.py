"""Alta metal (aluminum) blinds for the online order pages: writes scripts/alta_products/alta-aluminum-blinds.json,
which scripts/import-alta.py folds into src/_data/alta.json.

Usage (from the repo folder):
  python3 -I scripts/alta_products/alta-aluminum-blinds.py ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/Metal_Blinds_-_Product_Specifications_Guide_US_-_OCT_2026.pdf

Grids come from "Metal Blinds Price Grids" (AMB-1 Essentials 1", AMB-2 Prime, AMB-3 Macro 2" with
channel valance) and the channel valance charge from "Metal Blinds Surcharges". The spec guide gives
the size limits (1" cordless: 120" x 120", 50 sq ft; 2" Lift & Lock: 120" x 84", 70 sq ft); sizes
past them are left out of the grids. Neither guide lists colors. Prime's colors come from Alta's
aluminum blinds web page (Dec 2026), which shows only Prime 1" (G8) swatches; Essentials and Macro
colors aren't listed anywhere we have, so customers type one (or leave it blank and we help on the call).
Neither the page nor the guides say which colors count as "Premium Finishes" (+10%), so no color carries it.
No BLISS motor exists for metal blinds.
"""
import json, os, re, subprocess, sys
import pdfplumber

price_pdf, spec_pdf = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alta-aluminum-blinds.json")


def num(t):
    return int(t.replace("$", "").replace('"', "").replace(",", "")) if re.fullmatch(r"\$?[\d,]+\"?", t) else None


def page_lines(page):
    words = page.extract_words(x_tolerance=1.5)
    lines = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if lines and abs(lines[-1][0] - w["top"]) < 3: lines[-1][1].append(w)
        else: lines.append([w["top"], [w]])
    for L in lines: L[1].sort(key=lambda w: w["x0"])
    return lines


def grids_on_page(page, prefix):
    """Every price grid on the page, as {code: (widths, heights, rows)}, read by column position."""
    lines = page_lines(page)
    words = [w for L in lines for w in L[1]]
    out, i = {}, 0
    while i < len(lines):
        head = lines[i][1]
        if head[0]["text"] != "WIDTH":
            i += 1; continue
        # The grid's code sits above WIDTH at the left margin, as "AWB-3" or "AWB-" with the digit below.
        above = [w for w in words if w["top"] < lines[i][0] and w["x0"] < 75 and lines[i][0] - w["top"] < 80]
        code = None
        for w in sorted(above, key=lambda w: w["top"]):
            if re.fullmatch(prefix + r"-\d", w["text"]): code = w["text"]
            elif w["text"] == prefix + "-":
                d = [v for v in above if re.fullmatch(r"\d", v["text"]) and 0 < v["top"] - w["top"] < 30]
                if d: code = prefix + "-" + d[0]["text"]
        cols = [(num(w["text"]), w["x1"]) for w in head if num(w["text"]) is not None]
        rows, k = {}, i + 1
        while k < len(lines):
            t = lines[k][1]
            if t[0]["text"] in ("WIDTH",) or t[0]["text"].startswith(prefix) or "Alta Window Fashions" in " ".join(w["text"] for w in t): break
            ns = [w for w in t if num(w["text"]) is not None]
            if ns and ns[0]["x0"] < cols[0][1] - 25:
                row = {}
                for w in ns[1:]:
                    c = min(cols, key=lambda c: abs(c[1] - w["x1"]))
                    if abs(c[1] - w["x1"]) < 14: row[c[0]] = num(w["text"])
                rows[num(ns[0]["text"])] = row
            k += 1
        out[code] = ([c[0] for c in cols], sorted(rows), rows)
        i = k
    return out


def monotonic(code, widths, heights, p):
    """Same fix as import-alta.py: never charge less for a bigger blind."""
    fixed = []
    for r in range(len(p)):
        for c in range(len(widths)):
            v = p[r][c]
            if v is None: continue
            m = max([v] + ([p[r][c - 1]] if c and p[r][c - 1] else []) + ([p[r - 1][c]] if r and p[r - 1][c] else []))
            if m != v: fixed.append(f"{code} {widths[c]}x{heights[r]}: {v} -> {m}"); p[r][c] = m
    return fixed


# --- Price grids ---
# --- Price grids ---
raw = {}
with pdfplumber.open(price_pdf) as pdf:
    for page in pdf.pages:
        t = page.extract_text() or ""
        if "Metal Blinds Price Grids" in t and "WIDTH" in t:
            raw.update(grids_on_page(page, "AMB"))
assert sorted(raw) == ["AMB-1", "AMB-2", "AMB-3"], sorted(raw)

# --- Size limits (spec guide size standards) ---
spec = subprocess.run(["pdftotext", "-layout", spec_pdf, "-"], capture_output=True, text=True).stdout
def limits(title):
    s = spec[spec.index(title):]
    s = s[:s.index("Notes")]
    get = lambda k: int(re.search(k + r"\s+(\d+)", s).group(1))
    return get(r"Max\. Width"), get(r"Max\. Height"), get(r"Max\. Area \(sq\. ft\.\)")
one, two = limits("1\" BLINDS"), limits("2\" BLINDS")
# Essentials and Prime are 1" slats (the price guide offers the channel valance, a 1" part, only on
# those two); Macro is the 2" blind.
LIM = {"AMB-1": one, "AMB-2": one, "AMB-3": two}

grids, fixes = {}, []
for code, (widths, heights, rows) in sorted(raw.items()):
    mw, mh, ma = LIM[code]
    # Like Alta's square-footage charts for other blinds: "width to" x "height to", nearest sq ft.
    ok = lambda w, h: w <= mw and h <= mh and w * h / 144 < ma + 0.5
    hs = [h for h in heights if h <= mh]
    p = [[rows[h].get(w) if ok(w, h) else None for w in widths] for h in hs]
    fixes += monotonic(code, widths, hs, p)
    grids[code] = {"w": widths, "h": hs, "p": p}

# --- Channel valance surcharge (price guide text) ---
pg = subprocess.run(["pdftotext", "-layout", price_pdf, "-"], capture_output=True, text=True).stdout
sur = pg[pg.index("Metal Blinds Design Option Surcharges"):]
valance = int(re.search(r"Channel Valance\S*\s+\$(\d+)", sur).group(1))

# Colors as named on altawindowfashions.com/product/aluminum-blinds (all labeled "G8 - Prime 1\"").
PRIME_COLORS = sorted([
    "Alabaster", "Antique", "Beige", "Black", "Bright Aluminum", "Brushed Aluminum", "Brushed Aluminum Perforated",
    "Brushed Nickel Texture", "Brushed Patina", "Canvas", "Chalk White", "Champagne Mist", "China Blue", "Copperite",
    "Dark Bronze", "Evening Snow", "Low Gloss Black", "Matte Alabaster", "Matte Mushroom", "Mushroom", "Pearl",
    "Pebble", "Pewter Gray", "Polar Bear", "Pure White", "Quartz", "Raw Umber", "Sand", "Smokey Gray", "Snow Gloss",
    "Squirrel Gray", "Vanilla", "White", "White Cap"])

materials = [
    {"id": "essentials", "label": 'Essentials 1"', "group": '1" slats', "grid": "AMB-1", "colors": []},
    {"id": "prime", "label": 'Prime 1"', "group": '1" slats', "grid": "AMB-2", "colors": PRIME_COLORS},
    {"id": "macro", "label": 'Macro 2", valance included', "group": '2" slats', "grid": "AMB-3", "colors": []},
]

product = {
    "slug": "alta-aluminum-blinds", "name": "Aluminum Blinds",
    "image": "/assets/img/windows/alta-aluminum-blinds-1.jpg",
    "images": ["/assets/img/windows/alta-aluminum-blinds-1.jpg", "/assets/img/windows/alta-aluminum-blinds-2.jpg"],
    "blurb": "Durable metal blinds with 1\" or 2\" slats, made to your measurements. Cordless, with a wand to tilt the slats. "
             "The 2\" Macro blinds come with a matching valance.",
    "material_label": "Collection", "min_w": 13, "min_h": 12, "materials": materials, "kind": "blind", "height_rule": "longest",
    "depth": 'at least 1-3/4" deep for 1" slats (2-1/4" with a channel valance), or 2-7/8" for 2" slats, for the blind to sit fully inside, flush with the frame. A shallower frame can still work with the blind sticking out a little. We\'ll go over it when we call.',
    "options": [
        {"key": "lift", "label": "Lift", "choices": [{"v": "cl", "label": "Cordless (included)", "add": 0}]},
        {"key": "val", "label": "Valance", "choices": [
            {"v": "n", "label": "No valance", "add": 0, "quiet": True},
            {"v": "cv", "label": "Channel valance", "add": valance, "only": ["essentials", "prime"]}]}],
}

json.dump({"product": product, "grids": grids}, open(OUT, "w"), indent=1, ensure_ascii=False)
print("limits 1\"", one, "2\"", two, "channel valance", valance)
for c, g in grids.items():
    print(c, "w", g["w"], "h", g["h"], "cells", sum(v is not None for r in g["p"] for v in r))
    for h, r in zip(g["h"], g["p"]): print("  ", h, r)
for f in fixes: print("  adjusted", f)
print("wrote", OUT)
