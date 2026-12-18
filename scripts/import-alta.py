"""Build src/_data/alta.json, the Alta products sold online, from Alta's dealer PDFs.

Usage (from the repo folder, with the PDFs downloaded from Alta's dealer site):
  python3 scripts/import-alta.py ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/Honeycomb_Shades_-_Product_Specifications_Guide_US_-_NOV_2026.pdf

Grid prices are Alta's suggested retail, in whole dollars, for the size bracket a blind
falls into ("width to" x "height to"). The site sells at shop.json alta.discount off them.
Run it again when Alta sends a new price guide, then check the summary it prints.
"""
import json, re, subprocess, sys
import pdfplumber

price_pdf, honeycomb_pdf = sys.argv[1], sys.argv[2]
OUT = "src/_data/alta.json"

# --- Price grids, read by column position so gaps in a row land in the right column ---
CODE = re.compile(r"^(AHS-\d+|AFW-(A1|A2|WN1|PG1|PG2)|AVB-\d)$")
def num(t):
    return int(t.replace("$", "").replace('"', "").replace(",", "")) if re.fullmatch(r"\$?[\d,]+\"?", t) else None

grids, names = {}, {}
with pdfplumber.open(price_pdf) as pdf:
    for page in pdf.pages:
        words = page.extract_words(x_tolerance=1.5)
        lines = []
        for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
            if lines and abs(lines[-1][0] - w["top"]) < 3: lines[-1][1].append(w)
            else: lines.append([w["top"], [w]])
        for L in lines: L[1].sort(key=lambda w: w["x0"])
        i = 0
        while i < len(lines):
            toks = lines[i][1]
            code = next((w["text"] for w in toks[:2] if CODE.match(w["text"])), None)
            if not code and toks[0]["text"] == "AFW-":  # "AFW-" and "WN1" sit on separate lines
                code = next(("AFW-" + lines[j][1][0]["text"] for j in range(i + 1, min(i + 4, len(lines)))
                             if re.fullmatch(r"WN\d", lines[j][1][0]["text"])), None)
            if not code or code in grids: i += 1; continue
            j = i
            while j < len(lines) and not any(w["text"] == "WIDTH" for w in lines[j][1]): j += 1
            if j >= len(lines): break
            names[code] = " ".join(w["text"] for L in lines[i:j] for w in L[1])
            head = lines[j][1]
            cols = [(num(w["text"]), w["x1"]) for w in head if num(w["text"]) is not None]
            sv = next((w["x1"] for w in head if w["text"] == "SV"), None)  # single-vane column: not sold
            rows = {}
            k = j + 1
            while k < len(lines):
                t = lines[k][1]
                txt = " ".join(w["text"] for w in t)
                if CODE.match(t[0]["text"]) or t[0]["text"] in ("SV", "AFW-") or txt.startswith("Notes") or "Alta Window Fashions" in txt: break
                ns = [w for w in t if num(w["text"]) is not None]
                if ns and ns[0]["x0"] < cols[0][1] - 25:
                    row = {}
                    for w in ns[1:]:
                        if sv and abs(w["x1"] - sv) < 12: continue
                        c = min(cols, key=lambda c: abs(c[1] - w["x1"]))
                        if abs(c[1] - w["x1"]) < 14: row[c[0]] = num(w["text"])
                    rows[num(ns[0]["text"])] = row
                k += 1
            widths, heights = [c[0] for c in cols], sorted(rows)
            p = [[rows[h].get(w) for w in widths] for h in heights]
            # A few printed cells are lower than a smaller size next to them (typos in the guide).
            # Never charge less for a bigger blind: take the larger of the cell, the one left, and the one above.
            fixed = []
            for r in range(len(p)):
                for c in range(len(widths)):
                    v = p[r][c]
                    if v is None: continue
                    m = max([v] + ([p[r][c - 1]] if c and p[r][c - 1] else []) + ([p[r - 1][c]] if r and p[r - 1][c] else []))
                    if m != v: fixed.append(f"{code} {widths[c]}x{heights[r]}: {v} -> {m}"); p[r][c] = m
            grids[code] = {"w": widths, "h": heights, "p": p}
            for f in fixed: print("  adjusted", f)
            i = k

# Vertical valances: one price per width bracket, square or rounded corners, by vane grid.
text = subprocess.run(["pdftotext", "-layout", price_pdf, "-"], capture_output=True, text=True).stdout
valance = {}
for m in re.finditer(r"ALL FABRICS IN PRICE CHART (AVB-\d)\s+([\d\s]+?)\n\s*\((NO RETURNS, SQUARE CORNER|ROUND CORNER)\)", text):
    valance.setdefault(m.group(1), {})["sq" if "SQUARE" in m.group(3) else "rd"] = [int(x) for x in m.group(2).split()]

# --- Honeycomb fabrics and colors, from the honeycomb spec guide ---
hc = subprocess.run(["pdftotext", "-layout", honeycomb_pdf, "-"], capture_output=True, text=True).stdout
fab_names = {m.group(2): m.group(1).strip().rstrip("*")
             for m in re.finditer(r'^\s*(\S[^\n]*?)\s{2,}(H[A-Z]?\d+R?|HF\d+|HP\d+)\s{2,}(?:Single|Double|Hybrid\w*)\s', hc, re.M)}
colors = {}
for m in re.finditer(r"\b(H[A-Z]?\d+R?|HF\d+|HP\d+)\s{2,}(\d{3,4})\*?\s{2,}([A-Z][A-Za-z'\-/&. ]+?)\*?\s{2,}\d{3}\b", hc):
    c = m.group(3).strip()
    c = {"Piccadily": "Piccadilly"}.get(c, c)  # typo in Alta's guide (H29); H28 and H39 spell it right
    if c not in colors.setdefault(m.group(1), []): colors[m.group(1)].append(c)

def honeycomb_label(raw):
    if "Hybrid" in raw:  # e.g. 'Coastal Allure - 2" Hybrid Pleat - Light FIltering'
        return raw.split(" - ")[0].strip() + ', 2" hybrid pleat', "Light filtering"
    cell = re.search(r'(\d+(?:-\d+)?/\d+)"', raw)
    name = re.sub(r'\d+(?:-\d+)?/\d+"\s*', "", raw).replace(" - Light FIltering", "").replace(" - ", " ").strip()
    light = "Blackout" if "Blackout" in name else "Room darkening" if "Room Darkening" in name else \
            "Sheer" if "Sheer" in name else "Light filtering"
    name = re.sub(r"\s*(Blackout|Room Darkening|Semi-Sheer|Sheer|Light Filtering)\b", "", name).strip()
    size = f'{cell.group(1)}" cell' if cell else ("2\" hybrid pleat" if "Hybrid" in raw else "")
    name = name.replace("Hybrid Pleat", "").strip()
    return f"{name}, {size}" if size else name, light

honeycomb = []
for code in [f"AHS-{n}" for n in range(1, 22)]:
    for fc in re.findall(r"\((H\w+)\)", names[code]):
        label, light = honeycomb_label(fab_names[fc])
        honeycomb.append({"id": fc, "label": label, "group": light, "grid": code, "colors": colors[fc]})
honeycomb.sort(key=lambda f: (["Light filtering", "Sheer", "Room darkening", "Blackout"].index(f["group"]), f["label"]))

# --- Faux wood: color charts from the Faux Wood Blinds spec guide (Oct 2026) ---
WN = ["Blooming Jasmine", "Canvas", "Cotton", "Flannel", "Gathered Gray", "Gray Owl", "Old Linen", "Pearl",
      "Silhouette", "Soft Whisper", "Snow", "Ultra White", "Wrought Iron"]
faux = [
    {"id": "A1", "label": '2" Advantage', "group": '2" slats', "grid": "AFW-A1", "colors": ["Lily", "Textured Lily", "Greek Villa", "Gravel"]},
    {"id": "A2", "label": '2" Advantage wood tones', "group": '2" slats', "grid": "AFW-A2", "colors": ["Pecan Pie", "Walnut Grove"]},
    {"id": "WN2", "label": '2" Whites & Neutrals', "group": '2" slats', "grid": "AFW-WN1",
     "colors": WN + ["Textured Cotton", "Textured Gray Owl", "Textured Pearl", "Textured Pure White", "Textured Soft Whisper"]},
    {"id": "PG1", "label": '2" Premium Grain I', "group": '2" slats', "grid": "AFW-PG1", "colors": ["Campfire Ash", "Canyon", "Down Home", "Heathered", "Sterling Gray", "Slate"]},
    {"id": "PG2", "label": '2" Premium Grain II', "group": '2" slats', "grid": "AFW-PG2", "colors": ["Blonde Hickory", "Colonial Maple", "Early American", "Gray Ashwood", "Sierra Spruce", "Special Walnut"]},
    {"id": "WN25", "label": '2½" Whites & Neutrals', "group": '2½" slats', "grid": "AFW-WN1", "colors": WN},
]

# --- Vertical blinds: vane collections by price grid. Colors were read from Alta's website
# (scripts/alta_vertical_colors.json), since the dealer guides don't list them. The swatch
# pictures in src/assets/img/alta/vertical/ were cut from a PDF of Alta's vertical blinds page. ---
import os
_vc = json.load(open(os.path.join(os.path.dirname(__file__), "alta_vertical_colors.json")))
vcolors, vswatches = _vc["colors"], _vc.get("swatches", {})
vertical = []
for n in range(1, 9):
    code = f"AVB-{n}"
    for v in re.findall(r"•\s*([A-Za-z][A-Za-z .'-]*?)(?=\s*•|$)", names[code]):
        vid = re.sub(r"\W+", "-", v.strip().lower())
        vertical.append({"id": vid, "label": v.strip(), "group": f"Price group {n}", "grid": code, "colors": vcolors.get(vid, []), "swatches": vswatches.get(vid, {})})

products = [
    {"slug": "alta-faux-wood-blinds", "name": "Faux Wood Blinds", "image": "/assets/img/windows/alta-faux-wood-blinds-1.jpg",
     "images": ["/assets/img/windows/alta-faux-wood-blinds-1.jpg", "/assets/img/windows/alta-faux-wood-blinds-2.jpg"],
     "blurb": "Moisture-resistant faux wood blinds that look like painted or stained wood, made to your measurements. Cordless with a wand tilt, and a 3\" decorative valance.",
     "material_label": "Collection", "min_w": 12, "min_h": 12, "materials": faux, "kind": "blind", "height_rule": "longest",
     "depth": 'at least 1-1/8" deep for 2" slats, or 1-1/4" for 2-1/2" slats. For the blind to sit fully inside, flush with the frame: 3-1/2" (3-3/4" for 2-1/2" slats).',
     "options": [{"key": "lift", "label": "Lift", "choices": [
         {"v": "xl", "label": "Cordless XL (included)", "add": 0},
         {"v": "ll", "label": "Cordless Lift & Lock", "add": 110}]}]},
    {"slug": "alta-honeycomb-shades", "name": "Honeycomb Shades", "image": "/assets/img/windows/alta-honeycomb-shades-1.jpg",
     "images": ["/assets/img/windows/alta-honeycomb-shades-1.jpg", "/assets/img/windows/alta-honeycomb-shades-2.jpg"],
     "blurb": "Cellular shades that help insulate your windows, in light-filtering, room-darkening, and blackout fabrics. Cordless and made to your measurements.",
     "material_label": "Fabric", "min_w": 12, "min_h": 12, "materials": honeycomb, "kind": "shade", "height_rule": "longest",
     "depth": 'at least 3/4" deep, or 1-5/8" for 1-1/4" cell fabrics. For the shade to sit fully inside, flush with the frame: 2-1/8" (3" for 1-1/4" cells).',
     "options": [{"key": "lift", "label": "Lift", "choices": [
         {"v": "cl", "label": "Cordless (included, up to 84\" tall)", "name": "Cordless", "add": 0, "limit": {"h": 84, "unless": {"key": "motor", "v": "m"}}},
         {"v": "td", "label": "Top-down/bottom-up, cordless (up to 84\" tall)", "name": "Top-down/bottom-up, cordless", "add": 106, "limit": {"h": 84, "unless": {"key": "motor", "v": "m"}}}]},
        # BLISS Automation 2.0 rechargeable (IRB Li-Ion) motor, price guide PG-33 and PG-130.
        # Rules are [width to, height to, list $]; the first that fits applies. TDBU adds $50.
        {"key": "motor", "label": "Motor", "choices": [
         {"v": "n", "label": "No motor", "add": 0, "quiet": True},
         {"v": "m", "label": "Motorized, rechargeable battery", "add": {
             "motor": [[30, 60, 275], [120, 60, 325], [48, 108, 325], [120, 108, 375]],
             "with": {"key": "lift", "v": "td", "add": 50}}}]},
        {"key": "remote", "label": "Remote", "needs": "motor", "choices": [
         {"v": "n", "label": "No remote (I have one)", "add": 0, "quiet": True},
         {"v": "w", "label": "5-channel remote, white", "add": 50},
         {"v": "b", "label": "5-channel remote, black", "add": 50}]},
        {"key": "charger", "label": "Charger", "needs": "motor", "choices": [
         {"v": "n", "label": "No charger (I have one)", "add": 0, "quiet": True},
         {"v": "c10", "label": "Plug-in charger, 10 ft cord", "add": 30},
         {"v": "c16", "label": "Plug-in charger, 16 ft cord", "add": 35}]}]},
    {"slug": "alta-vertical-blinds", "name": "Vertical Blinds", "image": "/assets/img/windows/alta-vertical-blinds-1.jpg",
     "images": ["/assets/img/windows/alta-vertical-blinds-1.jpg", "/assets/img/windows/alta-vertical-blinds-2.jpg"],
     "blurb": "Vertical blinds for sliding doors and wide windows, with a sculpted headrail and a traveling wand that tilts the vanes and opens the blind.",
     "material_label": "Vane collection", "min_w": 12, "min_h": 12, "materials": vertical, "kind": "blind", "height_rule": "shortest",
     "depth": 'at least 2" deep. For the headrail to sit fully inside, flush with the frame: 3-1/2" (4-1/2" with a valance).',
     "options": [
         {"key": "stack", "label": "Opens to", "choices": [
             {"v": "l", "label": "Left (stacks left)", "add": 0}, {"v": "r", "label": "Right (stacks right)", "add": 0},
             {"v": "s", "label": "Split (opens from the center)", "add": 0}]},
         {"key": "val", "label": "Valance", "choices": [
             {"v": "n", "label": "No valance", "add": 0},
             {"v": "sq", "label": "Valance, square corners", "add": "valance:sq"},
             {"v": "rd", "label": "Valance, rounded corners", "add": "valance:rd"}]}]},
]

# Swatch pictures for faux wood and honeycomb, cut from PDFs of Alta's product pages
# (scripts/alta_faux_wood_swatches.json, scripts/alta_honeycomb_swatches.json).
for p, f in ((products[0], "alta_faux_wood_swatches.json"), (products[1], "alta_honeycomb_swatches.json")):
    path = os.path.join(os.path.dirname(__file__), f)
    sw = json.load(open(path))["swatches"] if os.path.exists(path) else {}
    for m in p["materials"]:
        m["swatches"] = {c: u for c, u in sw.get(m["id"], {}).items() if c in m["colors"]}

# More product lines, one file each, written by scripts/alta_products/<slug>.py from the
# price guide and that line's spec guide. Each file is {"product": {...}, "grids": {...}}.
# Swatch pictures for them live in scripts/alta_swatches/<slug>.json ({"swatches": {material: {color: url}}}).
import glob
here = os.path.dirname(__file__)
skip = set(filter(None, os.environ.get("ALTA_SKIP", "").split(",")))   # e.g. ALTA_SKIP=alta-roller-shades
for f in sorted(glob.glob(os.path.join(here, "alta_products", "*.json"))):
    if os.path.basename(f)[:-5] in skip: continue
    extra = json.load(open(f))
    p = extra["product"]
    swf = os.path.join(here, "alta_swatches", p["slug"] + ".json")
    sw = json.load(open(swf))["swatches"] if os.path.exists(swf) else {}
    for m in p["materials"]:
        m["swatches"] = {c: u for c, u in sw.get(m["id"], {}).items() if c in m["colors"]}
    products.append(p)
    grids.update(extra["grids"])
    valance.update(extra.get("valance", {}))

used = {m["grid"] for p in products for m in p["materials"]}
out = {"source": price_pdf.split("/")[-1], "products": products,
       "grids": {k: v for k, v in grids.items() if k in used}, "valance": valance}
json.dump(out, open(OUT, "w"), indent=1)
for p in products:
    print(p["name"], len(p["materials"]), "choices,", sum(len(m["colors"]) for m in p["materials"]), "colors")
print("grids", sorted(out["grids"]), "valance", sorted(valance))
