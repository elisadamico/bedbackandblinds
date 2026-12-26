"""Alta Sheer Shadings for online ordering: writes alta-sheer-shadings.json next to this file,
which scripts/import-alta.py folds into src/_data/alta.json.

Usage (from the repo folder):
  python3 -I scripts/alta_products/alta-sheer-shadings.py \
      ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/Sheer_Shadings_-_Product_Specifications_Guide_US_-_OCT_2026.pdf

Prices: grids ASH-1 to ASH-3 ("Sheer Shadings Price Grids"), "Sheer Shadings Surcharges", and the
BLISS Automation 2.0 IRB (Li-Ion) Sheer Shadings motor table.

Much of the spec guide's collection chart is in a font that pdftotext can't decode (names, codes,
and color numbers come out as symbols), so the fabric and color list below was read off the Oct 2026
guide by eye. The script checks it against every row it can read and against the guide's color count,
and says so if a new guide disagrees.
"""
import json, os, re, subprocess, sys
import pdfplumber, pymupdf

price_pdf, spec_pdf = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = "alta-sheer-shadings"

# --- Price grids (same column-position method as import-alta.py) ---
CODE = re.compile(r"^ASH-\d+$")
def num(t):
    return int(t.replace("$", "").replace('"', "").replace(",", "")) if re.fullmatch(r"\$?[\d,]+\"?", t) else None

def read_grids(pdf_path, code_re, page_re):
    pages = [i for i, p in enumerate(pymupdf.open(pdf_path)) if re.search(page_re, p.get_text())]
    grids, fixes = {}, []
    with pdfplumber.open(pdf_path) as pdf:
        for pi in pages:
            words = pdf.pages[pi].extract_words(x_tolerance=1.5)
            lines = []
            for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
                if lines and abs(lines[-1][0] - w["top"]) < 3: lines[-1][1].append(w)
                else: lines.append([w["top"], [w]])
            for L in lines: L[1].sort(key=lambda w: w["x0"])
            i = 0
            while i < len(lines):
                toks = lines[i][1]
                code = next((w["text"] for w in toks[:2] if code_re.match(w["text"])), None)
                if not code or code in grids: i += 1; continue
                j = i
                while j < len(lines) and not any(w["text"] == "WIDTH" for w in lines[j][1]): j += 1
                if j >= len(lines): break
                head = lines[j][1]
                cols = [(num(w["text"]), w["x1"]) for w in head if num(w["text"]) is not None]
                rows, k = {}, j + 1
                while k < len(lines):
                    t = lines[k][1]
                    txt = " ".join(w["text"] for w in t)
                    if code_re.match(t[0]["text"]) or t[0]["text"] == "•" or txt.startswith("Notes") \
                            or "Alta Window Fashions" in txt: break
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
                # Never charge less for a bigger shade: larger of the cell, the one left, and the one above.
                for r in range(len(p)):
                    for c in range(len(widths)):
                        v = p[r][c]
                        if v is None: continue
                        m = max([v] + ([p[r][c - 1]] if c and p[r][c - 1] else []) + ([p[r - 1][c]] if r and p[r - 1][c] else []))
                        if m != v: fixes.append(f"{code} {widths[c]}x{heights[r]}: {v} -> {m}"); p[r][c] = m
                grids[code] = {"w": widths, "h": heights, "p": p}
                i = k
    return grids, fixes

grids, fixes = read_grids(price_pdf, CODE, r"ASH-\d")

# Which fabrics each grid prices: the bullets sit above, beside, and below the grid code.
text = subprocess.run(["pdftotext", "-layout", price_pdf, "-"], capture_output=True, text=True).stdout
start = text.index("Sheer Shadings Price Grids\n")
end = re.search(r"\nSheer Shadings Surcharges\s*\n", text[start:]).start() + start
grid_of, buf, cur = {}, [], None
for line in text[start:end].splitlines():
    m = re.match(r"\s*(ASH-\d+)\s", line + " ")
    if m: cur = m.group(1)
    buf += re.findall(r"\(([A-Z]{1,3}\d+[A-Z]?)\)", line)
    if "WIDTH TO" in line:
        for fc in buf: grid_of[fc] = cur
        buf = []

# --- Fabrics and colors (Sheer Shadings spec guide, Oct 2026; see the note at the top) ---
# id: (label, light level, max height in inches from the guide's Max Height chart, colors)
FABRICS = {
    "SS2": ('Sophisticate, 2" vanes', "Light filtering", 102,
            ["Eggnog", "Glacier", "Lily", "Mist", "Moonlight", "Natural Linen", "Pearl Grey", "Sandstone"]),
    "SS3": ('Sophisticate, 3" vanes', "Light filtering", 120,
            ["Eggnog", "Glacier", "Lily", "Mist", "Moonlight", "Natural Linen", "Pearl Grey", "Sandstone",
             "Flint", "Foothills", "Sandy Cove"]),
    "N8": ('Classic, 2-1/2" vanes', "Light filtering", 120,
           ["Applesauce", "Beige Glow", "Cityscape", "Dried Basil", "French Bread", "Snow Cap", "Sun Dream", "Oak Plank"]),
    "SA3": ('Coastal, 3" vanes', "Light filtering", 90,
            ["Foam", "Mystery", "Sand", "Sculpting Clay", "Summer Splash", "Silverton", "Hint of Sage", "Hint of Rosé"]),
    "SL12A": ('Aspen, 3" vanes', "Light filtering", 120,
              ["Fresh Snow", "Sugar Cookie", "Summer Sand", "Bedrock", "Piñon", "Rocky Trail", "Graphite", "Luna"]),
    "SL14B": ('Basketweave, 3" vanes', "Light filtering", 120,
              ["Sunlight", "Raffia", "Pinewood Forest", "Riverwalk", "Cedar Root", "Cobblestone"]),
    "SL13O": ('Oceanside, 3" vanes', "Light filtering", 120,
              ["Sandbar", "Macadamia", "Beach Pebbles", "Palm", "Terra", "Surfside"]),
    "SR2": ('Retreat room darkening, 2" vanes', "Room darkening", 102,
            ["Alpine", "Antique", "Nickel", "Sunset", "Swiss Coffee", "Cappuccino", "Green Tea", "Whipping Cream"]),
    "SR3": ('Retreat room darkening, 3" vanes', "Room darkening", 102,
            ["Alpine", "Antique", "Nickel", "Sunset", "Swiss Coffee", "Cappuccino", "Green Tea", "Whipping Cream"]),
    "N6": ('Villa room darkening, 2-1/2" vanes', "Room darkening", 102,
           ["Castle Stone", "Coral", "Cotton", "Fawn", "Graphite", "Spanish Olive", "Playa", "Washed Oak"]),
    "SL15A": ('Aspen room darkening, 3" vanes', "Room darkening", 102,
              ["Summer Sand", "Bedrock", "Piñon", "Rocky Trail", "Graphite", "Luna"]),
    "SL17B": ('Basketweave room darkening, 3" vanes', "Room darkening", 102,
              ["Sunlight", "Raffia", "Pinewood Forest", "Riverwalk", "Cedar Root", "Cobblestone"]),
    "SL16O": ('Oceanside room darkening, 3" vanes', "Room darkening", 102,
              ["Sandbar", "Macadamia", "Beach Pebbles", "Palm", "Terra", "Surfside"]),
}

# Check the list against the guide wherever its text can be read.
spec = subprocess.run(["pdftotext", "-layout", spec_pdf, "-"], capture_output=True, text=True).stdout
for m in re.finditer(r"^\s+(?:\S.*?\s{2,})?([A-Z][A-Za-z'é ]+?)\s{2,}(SS2|SS3|N8|N6|SA3|SR2|SR3|SL1\d[ABO])\s+\d{2,4}\s", spec, re.M):
    name, fid = re.split(r"\s{2,}", m.group(1).strip())[-1], m.group(2)
    if fid in FABRICS and name not in FABRICS[fid][3]: print(f"  CHECK: the guide lists {fid} '{name}', not in this script")
n = re.search(r"# of Colors\s+(\d+)", spec)
if not n or int(n.group(1)) != sum(len(f[3]) for f in FABRICS.values()):
    print("  CHECK: the guide's color count differs from this script's list:", n and n.group(1))
for fid, f in FABRICS.items():  # max heights
    m = re.search(r"\b" + fid + r"\s+[A-Za-z ]+?\s+(\d+)\"?\s*$", spec, re.M)
    if m and int(m.group(1)) != f[2]: print(f"  CHECK: {fid} max height is now {m.group(1)}\"")

# Fabrics whose maximum height is below their grid's tallest row get a trimmed copy of the grid,
# so the site won't quote a size Alta won't make (e.g. ASH-1 goes to 120" but Coastal stops at 90").
materials, out_grids = [], {}
for fid, (label, group, maxh, colors) in FABRICS.items():
    if fid not in grid_of: sys.exit(f"no price grid found for {fid}")
    code = grid_of[fid]; g = grids[code]
    if g["h"][-1] > maxh:
        keep = [i for i, h in enumerate(g["h"]) if h <= maxh or (i and g["h"][i - 1] < maxh)]
        code = f"{code}-H{maxh}"
        g = {"w": g["w"], "h": [g["h"][i] for i in keep], "p": [g["p"][i] for i in keep]}
        if g["h"][-1] != maxh: print(f"  CHECK: {fid} max height {maxh} isn't a grid row; rounded up to {g['h'][-1]}")
    out_grids[code] = g
    materials.append({"id": fid, "label": label, "group": group, "grid": code, "colors": colors})
materials.sort(key=lambda m: (["Light filtering", "Room darkening"].index(m["group"]), m["label"]))
unknown = set(grid_of) - set(FABRICS)
if unknown: print("  price guide lists fabrics not offered here:", sorted(unknown))

# Motor: BLISS IRB (Li-Ion), [width to, height to, list $], first fit applies. The spec guide caps
# motorized shadings at 50 sq ft for room-darkening fabrics (60 for light filtering); the engine
# can't tell fabrics apart here, so the 50 sq ft cap is applied to all, by width column.
motor = [[30, 60, 275], [120, 60, 325], [48, 120, 325]]
for w in [w for w in grids["ASH-1"]["w"] if w > 48]:
    h = min(120, int(50 * 144 / w * 8) / 8)
    h = int(h) if h == int(h) else h
    if h > 60: motor.append([w, h, 375])

product = {
    "slug": SLUG, "name": "Sheer Shadings",
    "image": f"/assets/img/windows/{SLUG}-1.jpg",
    "images": [f"/assets/img/windows/{SLUG}-1.jpg", f"/assets/img/windows/{SLUG}-2.jpg"],
    "blurb": "Soft fabric vanes float between two sheer layers. Tilt them open for a softly filtered view or closed for privacy, in light-filtering and room-darkening fabrics.",
    "material_label": "Fabric", "min_w": 12, "min_h": 16, "kind": "shade", "height_rule": "longest",
    "depth": 'at least 1" deep. For the shade to sit fully inside, flush with the frame: 3-5/16".',
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": [
            {"v": "loop", "label": "Continuous cord loop (included)", "add": 0, "quiet_with": {"key": "motor", "v": "m"}},
            {"v": "wand", "label": "Retractable wand", "add": 100},
            # Cordless lift: 18" wide and up, 84" tall at most, and Alta caps it at 60" tall up to 22"
            # wide and 72" up to 24" wide (min_w and caps, checked by alta-price.js).
            {"v": "cl", "label": 'Cordless lift (18" wide and up)', "add": {"rules": [[120, 84, 100]]},
             "min_w": 18, "caps": [[22, 60], [24, 72], [120, 84]]}]},
        {"key": "motor", "label": "Motor", "choices": [
            {"v": "n", "label": "No motor", "add": 0, "quiet": True},
            {"v": "m", "label": "Motorized, rechargeable battery", "add": {"motor": motor}, "allow": {"lift": ["loop"]}}]},
        {"key": "remote", "label": "Remote", "needs": "motor", "choices": [
            {"v": "n", "label": "No remote (I have one)", "add": 0, "quiet": True},
            {"v": "w", "label": "5-channel remote, white", "add": 50},
            {"v": "b", "label": "5-channel remote, black", "add": 50}]},
        {"key": "charger", "label": "Charger", "needs": "motor", "choices": [
            {"v": "n", "label": "No charger (I have one)", "add": 0, "quiet": True},
            {"v": "c10", "label": "Plug-in charger, 10 ft cord", "add": 30},
            {"v": "c16", "label": "Plug-in charger, 16 ft cord", "add": 35}]}],
}

# Sanity checks on option charges, so a new price guide that changes them gets noticed.
sur = text[end:end + 8000]
for label, want in (("Cordless Lift", 100), ("Retractable Wand", 100)):
    m = re.search(re.escape(label) + r"\s+\$(\d+)", sur)
    if not m or int(m.group(1)) != want: print(f"  CHECK: '{label}' is no longer ${want} in the price guide")
i = sur.find("IRB* (Li-Ion) Sheer Shadings")
if i < 0 or not all(f"${v}" in sur[i:i + 900] for v in (275, 325, 375)):
    print("  CHECK: the Sheer Shadings BLISS IRB motor table changed; update the motor rules")

json.dump({"product": product, "grids": dict(sorted(out_grids.items()))},
          open(os.path.join(HERE, SLUG + ".json"), "w"), indent=1, ensure_ascii=False)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors, grids", sorted(out_grids))
for f in fixes: print("  adjusted", f)
