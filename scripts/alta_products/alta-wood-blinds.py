"""Alta wood blinds for the online order pages: writes scripts/alta_products/alta-wood-blinds.json,
which scripts/import-alta.py folds into src/_data/alta.json.

Usage (from the repo folder):
  python3 -I scripts/alta_products/alta-wood-blinds.py ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/Wood_Blinds_-_Product_Specifications_Guide_US_-_JUN_2026.pdf

Grids come from "Cordless Wood Blinds Price Grids" (AWB-1, AWB-2, AWB-3) in the price guide, and the
Lift & Lock surcharge from "Wood Blinds Surcharges". Colors come from the spec guide's color chart.
Sizes Alta won't make (spec guide size and square-footage charts) are left out of the grids, and the
included Cordless XL lift carries its own, smaller size limits as a $0 size rule.
Wood blinds only have a wired (DC) BLISS motor, so no motor is offered online.
"""
import json, os, re, subprocess, sys
import pdfplumber

price_pdf, spec_pdf = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alta-wood-blinds.json")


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
raw = {}
with pdfplumber.open(price_pdf) as pdf:
    for page in pdf.pages:
        t = page.extract_text() or ""
        if "Wood Blinds" in t and "AWB-" in t and "WIDTH" in t and "Faux" not in t:
            raw.update(grids_on_page(page, "AWB"))
assert sorted(raw) == ["AWB-1", "AWB-2", "AWB-3"], sorted(raw)

# Sizes Alta makes with Cordless Lift & Lock, the largest lift offered here (spec guide, square
# footage chart): one blind up to 96" wide and 84" tall, 45 sq ft for 2" slats and 50 for 2-3/8".
# Alta's chart works on the grid's "width to" and "height to" sizes, so this does too.
LL_AREA = {"AWB-1": 45, "AWB-2": 45, "AWB-3": 50}
grids, fixes = {}, []
for code, (widths, heights, rows) in sorted(raw.items()):
    keep = [w for w in widths if w <= 96]
    # Alta's chart rounds to the nearest sq ft, so 2" at 96 x 66 (44.0) is allowed and 84 x 78 (45.5) is not.
    p = [[rows[h].get(w) if w * h / 144 < LL_AREA[code] + 0.5 and h <= 84 else None for w in keep] for h in heights]
    fixes += monotonic(code, keep, heights, p)
    grids[code] = {"w": keep, "h": heights, "p": p}

# --- Surcharges (price guide text) ---
pg = subprocess.run(["pdftotext", "-layout", price_pdf, "-"], capture_output=True, text=True).stdout
sur = pg[pg.index("Wood Blinds Surcharges\nWood Blinds Operating"):]
ll = int(re.search(r"Cordless Lift & Lock\s+\$(\d+)", sur).group(1))
assert re.search(r"Cordless XL\s+\$0\b", sur)

# --- Colors (spec guide color chart) ---
spec = subprocess.run(["pdftotext", "-layout", spec_pdf, "-"], capture_output=True, text=True).stdout
chart = spec[spec.index("COLOR CHART\n"):spec.index("CHARACTERISTICS OF WOOD BLINDS")]
smooth, special, wide = [], [], []
for m in re.finditer(r"^\s+([A-Z][A-Za-z ]+?)\*?\s{2,}(W2|WBR)-\d+(?:\s+(W238)-\d+)?\s*$", chart, re.M):
    name = m.group(1).strip()
    (smooth if m.group(2) == "W2" else special).append(name)
    if m.group(3): wide.append(name)

materials = [
    {"id": "W2", "label": '2" Smooth finish', "group": '2" slats', "grid": "AWB-1", "colors": smooth},
    {"id": "WBR", "label": '2" Specialty finish', "group": '2" slats', "grid": "AWB-2", "colors": special},
    {"id": "W238", "label": '2⅜" Smooth finish', "group": '2⅜" slats', "grid": "AWB-3", "colors": wide},
]

# Cordless XL (spec guide p. 6-7): up to 84" wide and 84" tall, 40 sq ft, by Alta's chart:
# 73" tall up to 78" wide, 78" tall up to 72", 84" tall up to 66". Bigger blinds need Lift & Lock.
XL = [[84, 66, 0], [78, 73, 0], [72, 78, 0], [66, 84, 0]]

product = {
    "slug": "alta-wood-blinds", "name": "Wood Blinds",
    "image": "/assets/img/windows/alta-wood-blinds-1.jpg",
    "images": ["/assets/img/windows/alta-wood-blinds-1.jpg", "/assets/img/windows/alta-wood-blinds-2.jpg"],
    "blurb": "Hardwood blinds in painted and stained finishes, made to your measurements with a 3\" valance. "
             "Cordless XL lift comes standard up to 84\" wide. Wider or larger blinds need Cordless Lift & Lock.",
    "material_label": "Collection", "min_w": 12, "min_h": 12, "materials": materials, "kind": "blind", "height_rule": "longest",
    "depth": 'at least 1-1/8" deep for 2" slats, or 1-1/4" for 2-3/8" slats. For the blind to sit fully inside, flush with the frame: 3-1/2" (3-3/4" for 2-3/8" slats).',
    "options": [{"key": "lift", "label": "Lift", "choices": [
        {"v": "xl", "label": "Cordless XL (included)", "add": {"rules": XL}},
        {"v": "ll", "label": "Cordless Lift & Lock", "add": ll}]}],
}

json.dump({"product": product, "grids": grids}, open(OUT, "w"), indent=1, ensure_ascii=False)
for m in materials: print(m["id"], m["grid"], len(m["colors"]), m["colors"])
for c, g in grids.items(): print(c, "w", g["w"], "h", g["h"], "cells", sum(v is not None for r in g["p"] for v in r))
print("Lift & Lock", ll)
for f in fixes: print("  adjusted", f)
print("wrote", OUT)
