"""Write scripts/alta_products/alta-natural-woven-shades.json (Alta Natural Woven Shades) from Alta's dealer PDFs.

Usage (from the repo folder):
  python3 -I scripts/alta_products/alta-natural-woven-shades.py ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/Natural_Woven_Shades_-_Product_Specifications_Guide_US_-_OCT_2026.pdf

Then run scripts/import-alta.py to fold it into src/_data/alta.json.

What it sells: the standard rectangular shade (6" front valance), continuous bead-chain loop or
cordless lift (both free), an optional light-filtering or room-darkening liner (priced by width),
and the BLISS 2.0 rechargeable motor.

Size limits the price engine can't check on its own are built into each fabric's grid:
- Over 96" wide needs a center seam. Only some fabrics can be seamed, and Alta adds 15% for the seam,
  so seamable fabrics get the 108/120 columns at +15% and the rest stop at 96".
- Each color has a largest area (spec guide, continuous loop, no liner), and any single shade over
  72 sq ft has to be split into a 2-on-1 headrail, which we don't sell online. A cell is left out
  (null) when even the smallest size it covers is over that area. Sizes near the line are caught
  by max_sqft, which alta-price.js checks exactly.
"""
import json, os, re, subprocess, sys
import pdfplumber

price_pdf, spec_pdf = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alta-natural-woven-shades.json")
SINGLE_MAX_SQFT = 72   # "Shades larger than 72 square feet must be made as 2-on-1 Headrail" (spec guide p. 5)
SEAM = 0.15            # "Seam 15%" (price guide PG-125)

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

# --- Price grids ANW-A .. ANW-G, read by column position (same method as import-alta.py) ---
CODE = re.compile(r"^ANW-[A-Z]$")
grids, members, fixed = {}, {}, []
with pdfplumber.open(price_pdf) as pdf:
    for page in pdf.pages:
        lines = lines_of(page)
        start, i = 0, 0
        while i < len(lines):
            toks = lines[i][1]
            code = next((w["text"] for w in toks[:2] if CODE.match(w["text"])), None)
            if not code or code in grids: i += 1; continue
            j = i
            while j < len(lines) and not any(w["text"] == "WIDTH" for w in lines[j][1]): j += 1
            if j >= len(lines): break
            txt = " ".join(w["text"] for L in lines[start:j] for w in L[1])
            members[code] = re.findall(r"•\s*(\d{4})\b", txt)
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
assert sorted(grids) == [f"ANW-{x}" for x in "ABCDEFG"], sorted(grids)

# --- Surcharges: liners by width (PG-125), BLISS 2.0 IRB (Li-Ion) motor (PG-126) ---
text = subprocess.run(["pdftotext", "-layout", price_pdf, "-"], capture_output=True, text=True).stdout
lin = re.search(r"Fixed Liner Shade Surcharges\s*\n\s*WIDTH TO\s+([\d\"\s]+?)\n\s*LIGHT-FILTERING\s+\$?([\d\s]+?)\n\s*ROOM DARKENING\s+\$?([\d\s]+?)\n", text)
lw = [int(x) for x in lin.group(1).replace('"', "").split()]
lf, rd = [int(x) for x in lin.group(2).split()], [int(x) for x in lin.group(3).split()]
assert len(lw) == len(lf) == len(rd), "liner table didn't parse"
assert re.search(r"Continuous Loop Control\s+\$0\s*\n\s*• Cordless Breeze\s+\$0", text), "lift prices changed (PG-125)"
assert re.search(r"• Seam\s+15%", text), "seam surcharge changed (PG-125)"
irb = re.search(r"IRB\* \(Li-Ion\) Natural Woven Shades Motor Surcharges(.*?)Internal Rechargeable Battery", text, re.S).group(1)
irb_prices = [int(x) for x in re.findall(r"\$(\d+)", irb)]
# Shaded areas, checked against the page picture (Oct 2026 guide): $275 up to 30" wide and 60" high,
# $375 over 48" wide and over 60" high, $325 elsewhere. The table stops at 96" wide.
assert irb_prices == [275, 325, 375], f"BLISS IRB table changed, check PG-126 by eye: {irb_prices}"
motor_rules = [[30, 60, 275], [96, 60, 325], [48, 144, 325], [96, 144, 375]]
for want in (r"5 Channel Remote White\s+\$50", r"Plug-In Charger Kit - 10'\s+\$30", r"Plug-In Charger Kit - 16'\s+\$35"):
    assert re.search(want, text), "BLISS accessory price changed: " + want

# --- Fabrics from the spec guide ---
spec = subprocess.run(["pdftotext", "-layout", spec_pdf, "-"], capture_output=True, text=True).stdout
INFO = re.compile(r"^\s*([A-Z]{3,4})\s+(\d{4})\s+([A-Z][A-Za-z ]+?)\s{2,}([A-Z][^\n]*?)\s{2,}[A-Z][A-Za-z ,]+?\s{2,}([A-G])\s+(Yes|No)\s+\S", re.M)
info = {}  # color code -> (fabric code, collection, full name, price group, seamable)
for m in INFO.finditer(spec):
    info[m.group(2)] = (m.group(1), m.group(3).strip(), m.group(4).strip(), m.group(5), m.group(6) == "Yes")
AREA = re.compile(r"^\s*([A-Z]{3,4})\s+(\d{4})\s+\S[^\n]*?\s{2,}(\d+)\s+(\d+)\s+(\d+)\s*$", re.M)
area = {}
loop = spec[spec.index("CONTINUOUS LOOP CONTROL SIZE SPECIFICATIONS"):spec.index("MOTORIZATION SPECIFICATIONS: MAXIMUM AREA")]
for m in AREA.finditer(loop):
    area[m.group(2)] = int(m.group(3))  # no liner
assert set(area) == set(info), (set(area) ^ set(info))
grid_of = {cc: code for code, ccs in members.items() for cc in ccs}
assert set(grid_of) == set(info), ("price guide vs spec guide colors differ", set(grid_of) ^ set(info))
for cc, (fc, coll, name, pg, seam) in info.items():
    assert grid_of[cc] == "ANW-" + pg, f"{name}: price group {pg} but listed under {grid_of[cc]}"

def cut_grid(code, limit, seam):
    """Alta's grid with the 15% seam charge over 96" (or no columns over 96"), less cells too big in area."""
    g = grids[code]
    keep = [i for i, w in enumerate(g["w"]) if seam or w <= 96]
    p = []
    for r, h in enumerate(g["h"]):
        row = []
        for i in keep:
            v, w = g["p"][r][i], g["w"][i]
            pw = g["w"][i - 1] if i else 0
            ph = g["h"][r - 1] if r else 0
            if v is not None and (pw + 0.125) * (ph + 0.125) > limit * 144: v = None
            if v is not None and w > 96: v = round(v * (1 + SEAM))
            row.append(v)
        p.append(row)
    while p and all(v is None for v in p[-1]): p.pop()
    return {"w": [g["w"][i] for i in keep], "h": g["h"][:len(p)], "p": p}

# Materials are collections. A color whose area limit is much lower than the rest of its collection
# (Lucca Coal) gets its own entry so it doesn't hold the others back.
by_coll = {}
for cc, (fc, coll, name, pg, seam) in info.items():
    by_coll.setdefault((fc, coll), []).append(cc)
materials, new_grids = [], {}
for (fc, coll), ccs in sorted(by_coll.items(), key=lambda x: x[0][1]):
    lim = {cc: min(SINGLE_MAX_SQFT, area[cc]) for cc in ccs}
    top = max(lim.values())
    parts = [[cc for cc in ccs if lim[cc] >= 0.8 * top]]
    parts += [[cc] for cc in ccs if lim[cc] < 0.8 * top]
    for n, part in enumerate(parts):
        pg, seam = info[part[0]][3], info[part[0]][4]
        limit = min(lim[cc] for cc in part)
        gcode = f"ANW-{pg}-{limit}" + ("S" if seam else "")
        if gcode not in new_grids: new_grids[gcode] = cut_grid("ANW-" + pg, limit, seam)
        cname = lambda cc: info[cc][2][len(coll):].strip() or info[cc][2]
        part.sort(key=cname)
        mid, label = (fc, coll) if n == 0 else (f"{fc}-{part[0]}", f"{coll} {cname(part[0])}")
        materials.append({"id": mid, "label": label, "group": f"Price group {pg}", "grid": gcode,
                          "colors": [cname(cc) for cc in part], "max_sqft": limit})
materials.sort(key=lambda m: (m["group"], m["label"]))

liner_rules = lambda prices: [[w, 144, v] for w, v in zip(lw, prices)]
product = {
    "slug": "alta-natural-woven-shades", "name": "Natural Woven Shades",
    "image": "/assets/img/windows/alta-natural-woven-shades-1.jpg",
    "images": ["/assets/img/windows/alta-natural-woven-shades-1.jpg", "/assets/img/windows/alta-natural-woven-shades-2.jpg"],
    "blurb": "Shades woven from bamboo, jute, grasses, and reeds, with a matching 6\" valance on top. Add a liner for privacy or a darker room. Made to your measurements.",
    "material_label": "Weave", "min_w": 10.5, "min_h": 12, "kind": "shade", "height_rule": "longest",
    "depth": 'at least 1-1/2" deep (1/2" with cordless lift). For the shade to sit fully inside, flush with the frame: 3-1/4" (2-1/4" with cordless lift).',
    "color_note": "Natural materials vary from shade to shade, so expect some differences in color and pattern. Liners are white on the street side.",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": [
            {"v": "cl", "label": "Bead chain loop (included)", "add": 0, "quiet_with": {"key": "motor", "v": "m"}},
            # Cordless lift: 18-1/2" to 96" wide, 20" to 96" high (spec guide p. 11). No charge.
            {"v": "cd", "label": "Cordless lift (included)", "add": {"rules": [[96, 96, 0]]}}]},
        {"key": "liner", "label": "Liner", "choices": [
            {"v": "n", "label": "No liner", "add": 0, "quiet": True},
            {"v": "lf", "label": "Privacy liner (light filtering)", "add": {"rules": liner_rules(lf)}},
            {"v": "rd", "label": "Room-darkening liner", "add": {"rules": liner_rules(rd)}}]},
        # BLISS Automation 2.0 rechargeable (IRB Li-Ion) motor, price guide PG-126. Up to 96" wide.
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
print(len(materials), "materials,", sum(len(m["colors"]) for m in materials), "colors,", len(new_grids), "grids")
print("liner widths", lw, "LF", lf, "RD", rd)
for f in fixed: print("  adjusted", f)
for m in materials: print(f'  {m["id"]:9} {m["label"]:18} {m["grid"]:10} {", ".join(m["colors"])}')
