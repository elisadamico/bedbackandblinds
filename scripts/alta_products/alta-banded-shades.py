"""Write scripts/alta_products/alta-banded-shades.json (Alta Banded Shades) from Alta's dealer PDFs.

Usage (from the repo folder):
  python3 -I scripts/alta_products/alta-banded-shades.py ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/Banded_Shades_-_Product_Specifications_Guide_US_-_OCT_2026.pdf

Then run scripts/import-alta.py to fold it into src/_data/alta.json.

What it sells: medium curved cassette, continuous bead-chain loop (Alta's standard), with
cordless lift and the BLISS 2.0 rechargeable motor as upgrades.

Each fabric has its own largest size (spec guide, "Shade Specifications", medium cassette), and the
price engine only knows a grid's largest "width to" and "height to". So each fabric points at a copy
of its Alta grid (ABS-1 .. ABS-6) cut down to that fabric's limits: e.g. "ABS-2-102x110" has the
same prices as ABS-2 but its last column reads 102 (priced as Alta's 112 column) and its last row 110.
"""
import json, os, re, subprocess, sys
import pdfplumber

price_pdf, spec_pdf = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alta-banded-shades.json")

def num(t):
    return int(t.replace("$", "").replace('"', "").replace(",", "")) if re.fullmatch(r"\$?[\d,]+\"?", t) else None

def lines_of(page):
    words = page.extract_words(x_tolerance=1.5)
    lines = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if lines and abs(lines[-1][0] - w["top"]) < 3: lines[-1][1].append(w)
        else: lines.append([w["top"], [w]])
    for L in lines: L[1].sort(key=lambda w: w["x0"])
    return lines

# --- Price grids ABS-1 .. ABS-6, read by column position (same method as import-alta.py) ---
CODE = re.compile(r"^ABS-\d$")
grids, members, fixed = {}, {}, []
with pdfplumber.open(price_pdf) as pdf:
    for page in pdf.pages:
        lines = lines_of(page)
        start = 0  # fabric names for a grid sit between the previous grid (or page top) and its WIDTH row
        i = 0
        while i < len(lines):
            toks = lines[i][1]
            code = next((w["text"] for w in toks[:2] if CODE.match(w["text"])), None)
            if not code or code in grids: i += 1; continue
            j = i
            while j < len(lines) and not any(w["text"] == "WIDTH" for w in lines[j][1]): j += 1
            if j >= len(lines): break
            txt = " ".join(w["text"] for L in lines[start:j] for w in L[1])
            members[code] = [n.strip() for n in re.findall(r"[—•]\s*([A-Z][A-Za-z ]+?)\s+-\s+11\d\"", txt)]
            head = lines[j][1]
            cols = [(num(w["text"]), w["x1"]) for w in head if num(w["text"]) is not None]
            rows, k = {}, j + 1
            while k < len(lines):
                t = lines[k][1]
                s = " ".join(w["text"] for w in t)
                if CODE.match(t[0]["text"]) or s.startswith("Notes") or s.startswith("•") or "Alta Window Fashions" in s: break
                ns = [w for w in t if num(w["text"]) is not None]
                if ns and ns[0]["x0"] < cols[0][1] - 25:
                    row = {}
                    for w in ns[1:]:
                        c = min(cols, key=lambda c: abs(c[1] - w["x1"]))
                        if abs(c[1] - w["x1"]) < 14: row[c[0]] = num(w["text"])
                    rows[num(ns[0]["text"])] = row
                k += 1
            widths, heights = [c[0] for c in cols], sorted(rows)
            p = [[rows[h].get(w) for w in widths] for h in heights]
            # Never charge less for a bigger shade: take the larger of the cell, the one left, and the one above.
            for r in range(len(p)):
                for c in range(len(widths)):
                    v = p[r][c]
                    if v is None: continue
                    m = max([v] + ([p[r][c - 1]] if c and p[r][c - 1] else []) + ([p[r - 1][c]] if r and p[r - 1][c] else []))
                    if m != v: fixed.append(f"{code} {widths[c]}x{heights[r]}: {v} -> {m}"); p[r][c] = m
            grids[code] = {"w": widths, "h": heights, "p": p}
            start = k
            i = k

assert sorted(grids) == [f"ABS-{n}" for n in range(1, 7)], sorted(grids)
for g in grids.values():
    assert all(v is not None for row in g["p"] for v in row), "gap in a banded grid"

# --- Surcharges and the BLISS 2.0 IRB (Li-Ion) motor table (price guide PG-10, PG-11) ---
text = subprocess.run(["pdftotext", "-layout", price_pdf, "-"], capture_output=True, text=True).stdout
cordless = int(re.search(r"Banded Shades Operating.*?Cordless Lift\s+\$(\d+) per shade", text, re.S).group(1))
irb = re.search(r"IRB\* \(Li-Ion\) Banded Shades Motor Surcharges(.*?)Internal Rechargeable Battery", text, re.S).group(1)
irb_prices = [int(x) for x in re.findall(r"\$(\d+)", irb)]
# The table is shaded areas, not cells: $275 up to 30" wide and 60" high; $375 over 48" wide and over
# 60" high; $325 everywhere else (checked against the page picture, Oct 2026 guide).
assert irb_prices == [275, 325, 375], f"BLISS IRB table changed, check PG-11 by eye: {irb_prices}"
motor_rules = [[30, 60, 275], [112, 60, 325], [48, 120, 325], [112, 120, 375]]
for want in (r"5 Channel Remote White\s+\$50", r"Plug-In Charger Kit - 10'\s+\$30", r"Plug-In Charger Kit - 16'\s+\$35"):
    assert re.search(want, text), "BLISS accessory price changed: " + want

# --- Fabrics, colors, and size limits from the spec guide ---
spec = subprocess.run(["pdftotext", "-layout", spec_pdf, "-"], capture_output=True, text=True).stdout
# Color chart: two fabrics per line, "DS53  Avalon  8527  Canyon  Gray/Silver   DS62 Indulgence ..."
CC = re.compile(r"\b((?:DS|AF|AR)\d{2,3})\s+([A-Z][A-Za-z ]+?)\s{2,}(\d{2,4})\s+([A-Za-z'][A-Za-z' ]+?)\s{2,}(White|Vanilla|Bronze|Black|Gray/Silver)\b")
colors, fab_name = {}, {}
for m in CC.finditer(spec):
    code, coll, color = m.group(1), m.group(2).strip(), m.group(4).strip()
    color = " ".join(w if w == "of" else w[:1].upper() + w[1:] for w in color.split())  # guide has a few in lowercase ("fine china")
    fab_name[code] = coll
    if color not in colors.setdefault(code, []): colors[code].append(color)
# Single panel, continuous loop, medium cassette: the first max width / max height pair per fabric.
SZ = re.compile(r"^\s*((?:DS|AF|AR)\d{2,3})\s+([A-Z][A-Za-z ]+?)\s{2,}(\d+)\"\s+(\d+)\"?\s", re.M)
limits = {}
for m in SZ.finditer(spec):
    limits.setdefault(m.group(1), (int(m.group(3)), int(m.group(4))))  # first table (page 7) wins

opacity = lambda n: "Room darkening" if n.endswith(" RD") else "Light filtering"
grid_of = {}
for code, names in members.items():
    for n in names:
        grid_of[n] = code
materials, new_grids = [], {}
for fid in sorted(colors, key=lambda c: fab_name[c]):
    name = fab_name[fid]
    g = grid_of.get(name)
    assert g, f"{name} not found under any ABS grid in the price guide"
    mw, mh = limits[fid]
    base = grids[g]
    wi = next(i for i, w in enumerate(base["w"]) if w >= mw)
    hi = next(i for i, h in enumerate(base["h"]) if h >= mh)
    code = f"{g}-{mw}x{mh}"
    new_grids[code] = {"w": base["w"][:wi] + [mw], "h": base["h"][:hi] + [mh],
                       "p": [row[:wi + 1] for row in base["p"][:hi + 1]]}
    label = name[:-3] + ", room darkening" if name.endswith(" RD") else name
    materials.append({"id": fid, "label": label, "group": opacity(name), "grid": code, "colors": colors[fid]})
materials.sort(key=lambda m: (["Light filtering", "Room darkening"].index(m["group"]), m["label"]))
missing = [n for n in grid_of if n not in fab_name.values()]
assert not missing, f"in the price guide but not the color chart: {missing}"

product = {
    "slug": "alta-banded-shades", "name": "Banded Shades",
    "image": "/assets/img/windows/alta-banded-shades-1.jpg",
    "images": ["/assets/img/windows/alta-banded-shades-1.jpg", "/assets/img/windows/alta-banded-shades-2.jpg"],
    "blurb": "Two layers of fabric with alternating sheer and solid bands. Slide the bands to let in soft light or line them up for privacy. Made to your measurements with a curved cassette on top.",
    "material_label": "Fabric", "min_w": 15, "min_h": 24, "kind": "shade", "height_rule": "longest",
    "depth": 'about 3-3/4" deep for the cassette to sit fully inside, flush with the frame. With a shallower frame, the cassette will stick out a little, or choose outside mount.',
    "color_note": "The cassette, bottom rail, and chain come in a color picked to go with your fabric.",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": [
            {"v": "cl", "label": "Bead chain loop (included)", "add": 0, "quiet_with": {"key": "motor", "v": "m"}},
            # Cordless lift: up to 84" wide and 84" high (spec guide, page 8).
            {"v": "cd", "label": "Cordless lift", "add": {"rules": [[84, 84, cordless]]}}]},
        # BLISS Automation 2.0 rechargeable (IRB Li-Ion) motor, price guide PG-11. No extra with other options.
        {"key": "motor", "label": "Motor", "choices": [
            {"v": "n", "label": "No motor", "add": 0, "quiet": True},
            {"v": "m", "label": "Motorized, rechargeable battery", "add": {"motor": motor_rules}, "allow": {"lift": ["cl"]}}]},
        {"key": "remote", "label": "Remote", "needs": "motor", "choices": [
            {"v": "n", "label": "No remote (I have one)", "add": 0, "quiet": True},
            {"v": "w", "label": "5-channel remote, white", "add": 50},
            {"v": "b", "label": "5-channel remote, black", "add": 50}]},
        {"key": "charger", "label": "Charger", "needs": "motor", "choices": [
            {"v": "n", "label": "No charger (I have one)", "add": 0, "quiet": True},
            {"v": "c10", "label": "Plug-in charger, 10 ft cord", "add": 30},
            {"v": "c16", "label": "Plug-in charger, 16 ft cord", "add": 35}]},
    ],
}

json.dump({"product": product, "grids": new_grids}, open(OUT, "w"), indent=1, ensure_ascii=False)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors,", len(new_grids), "grids")
print("cordless lift $", cordless)
for f in fixed: print("  adjusted", f)
for m in materials: print(f'  {m["id"]:6} {m["label"]:28} {m["grid"]:15} {", ".join(m["colors"])}')
