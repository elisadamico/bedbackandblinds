"""Builds the Graber wood blinds and composite blinds entries.

Source (Designer US list prices): Wood, Composite & Faux Wood Blinds price guide, November 2026
(the same PDF the faux wood importer reads), plus swatch-index.csv and the swatch and room photos.

Usage: python3 graber-wood-composite-blinds.py <wood price list.pdf> <swatch folder> <photos folder>
  <photos folder> holds wood-blinds/ and composite-and-faux-wood-blinds/.

Writes scripts/graber_products/out/graber-wood-blinds.json and out/graber-composite-blinds.json,
each {"product": {...}, "grids": {...}}, for merging into src/_data/graber.json.

Online scope: cordless lift with wand tilt (what Graber sells), one blind per headrail.
Wood: 12" to 84" wide, 12" to 86" tall (Authentic Hardwoods 78", Walnut 68").
Composite: 12" to 66" wide, 12" to 72" tall.
Left out: Elite accent color, custom color, high gloss and sandblast finish choices, specialty shapes,
multiple blinds on one headrail, cut-outs, and the 4½" Symphony and 5½" Craftsman valances on Elite
(the price guide lists their surcharge only for Traditions).
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "scripts/graber_products/out")
pdf, swdir, photodir = sys.argv[1:4]
text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
text = text.replace("Updated: 11/4/2026", " " * 18)   # a page stamp that sits on some grid and color lines

# Price grids: rows 'H" (cm)  p1 ... p16' for widths 24 ... 120 and heights 30 ... 120.
W = [24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90, 96, 106, 116, 120]
prices = text[:text.index("Options Pricing")]
raw, group, symphony, craftsman = {}, "", {}, {}
for line in prices.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: group = m.group(1); continue
    m = re.search(r'(\d+)"\s?\([\d.]+\)\s+([\d ]+)$', line)
    if group in "BCDEFGK" and m:
        nums = [int(x) for x in m.group(2).split()][:16]   # a stray page number can trail the row
        if len(nums) == 16: raw.setdefault(group, []).append((int(m.group(1)), nums))
    m = re.match(r"\s+(Symphony Valance|5 1/2\" Craftsman Valance)\s+([\d ]+)$", line)
    if group in "BC" and m:
        (symphony if m.group(1).startswith("Sym") else craftsman)[group] = [int(x) for x in m.group(2).split()]
assert all(len(raw[k]) == 16 and [r[0] for r in raw[k]] == list(range(30, 121, 6)) for k in "BCDEFGK"), {k: len(v) for k, v in raw.items()}
assert symphony["B"] == symphony["C"] and craftsman["B"] == craftsman["C"] and len(symphony["B"]) == 16 == len(craftsman["B"])

def grid(k, max_w, max_h):
    # Cordless lift only comes in the outlined part of each grid: trim to it.
    wi = [i for i, w in enumerate(W) if w <= max_w or (i and W[i - 1] < max_w)]
    rows = [(h, p) for n, (h, p) in enumerate(raw[k]) if h <= max_h or (n and raw[k][n - 1][0] < max_h)]
    return {"w": [W[i] for i in wi], "h": [h for h, _ in rows], "p": [[p[i] for i in wi] for _, p in rows]}

wood_grids = {f"GWB-{k}": grid(k, 84, 86) for k in "BCDEF"}
wood_grids["GWB-G"] = grid("G", 84, 78)
comp_grids = {"GCB-K": grid("K", 66, 72)}

# Colors (the color pages after the "Dealer US List" header): "Name   code" pairs within each price group.
colors_txt = text[text.rindex("Dealer US List"):]
def colors(k):
    seg = colors_txt[colors_txt.index(f"PRICE GROUP {k}:"):]
    seg = seg[seg.index("\n") + 1:]
    nxt = re.search(r"PRICE GROUP [A-Z]:", seg)
    seg = seg[:nxt.start()] if nxt else seg
    seg = "\n".join(l for l in seg.splitlines() if "NOTE" not in l and "Colors" not in l)
    found = re.findall(r"([A-Z][A-Za-z ]+?)\s{2,}((?:SB|R|C|M|W)?\d{3,4}|CUS[PS])\b", seg)
    return [(n.strip(), c) for n, c in found if not n.startswith("Custom Color")]
col = {k: colors(k) for k in "BCDEFGK"}

# Swatches: matched by name within the line (hardwoods by their own category, so hardwood Walnut
# never borrows the Walnut stain picture).
rows = list(csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))))
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
missing = []
def swatches(names, line, sub, prefix="", category=None):
    out_dir = os.path.join(ROOT, "src/assets/img/graber", sub)
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    for n in names:
        r = next((x for x in rows if x["line"] == line and x["name"].lower() == n.lower()
                  and (category is None or x["category"] == category)), None)
        if not r: missing.append(f"{sub}: {n}"); continue
        fn = prefix + slug(n) + ".jpg"
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75",
                        os.path.join(swdir, r["image"]), "--out", os.path.join(out_dir, fn)], capture_output=True, check=True)
        res[n] = f"/assets/img/graber/{sub}/{fn}"
    return res

def mat(id_, label, group, grid_, names, sw, **lim):
    return {"id": id_, "label": label, "group": group, "grid": grid_, "colors": names,
            "swatches": {c: sw[c] for c in names if c in sw}, **lim}

names = lambda k, keep=lambda n: True: [n for n, _ in col[k] if keep(n)]
wood_names = sorted({n for k in "BCDEF" for n, _ in col[k]})
wsw = swatches(wood_names, "Wood Blinds", "wood")
hard = names("G")
hsw = swatches(hard, "Wood Blinds", "wood", "hardwood-", "Authentic American Hardwoods")
WOOD = dict(min_w=12, max_w=84, min_h=12, max_h=86)
wood_mats = [
    mat("TW2", 'Traditions 2" wood', "Traditions", "GWB-B", names("B"), wsw, **WOOD),
    mat("TW238", 'Traditions 2⅜" wood', "Traditions", "GWB-C", names("C"), wsw, **WOOD),
    mat("TBW", 'Traditions 2" barnwood', "Traditions", "GWB-D", names("D", lambda n: "Barnwood" in n), wsw, **WOOD),
    mat("TDW", 'Traditions 2" distressed wood', "Traditions", "GWB-D", names("D", lambda n: "Distressed" in n), wsw, **WOOD),
    mat("EW2", 'Elite 2" wood, hand finished', "Elite", "GWB-E", names("E"), wsw, **WOOD),
    mat("EW238", 'Elite 2⅜" wood, hand finished', "Elite", "GWB-F", names("F"), wsw, **WOOD),
    mat("EH2", 'Elite 2" authentic hardwood', "Elite Authentic Hardwoods", "GWB-G", [n for n in hard if n != "Walnut"], hsw, **{**WOOD, "max_h": 78}),
    mat("EHW", 'Elite 2" authentic hardwood, Walnut', "Elite Authentic Hardwoods", "GWB-G", [n for n in hard if n == "Walnut"], hsw, **{**WOOD, "max_h": 68}),
]
assert all(m["colors"] for m in wood_mats)

# Valances (price guide pages 10 and 11). Symphony and 5½" Craftsman carry a surcharge by width on Traditions.
STD = ["TW2", "TW238", "EW2", "EW238"]
by_width = lambda row: {"rules": [[w, 86, row[i]] for i, w in enumerate(W) if w <= 84]}
wood_options = [{"key": "valance", "label": "Valance", "choices": [
    {"v": "cr35", "label": '3½" Craftsman valance (included)', "name": '3½" Craftsman valance', "add": 0, "only": STD},
    {"v": "lg35", "label": '3½" Legacy valance (included)', "name": "Legacy valance", "add": 0, "only": STD + ["TDW", "EH2", "EHW"]},
    {"v": "cl3", "label": '3" Classic valance (included)', "name": "Classic valance", "add": 0, "only": STD},
    {"v": "cl25", "label": '2½" Classic barnwood valance (included)', "name": "Classic barnwood valance", "add": 0, "only": ["TBW"]},
    {"v": "sy45", "label": '4½" Symphony valance', "name": "Symphony valance", "add": by_width(symphony["B"]), "only": ["TW2", "TW238"]},
    {"v": "cr55", "label": '5½" Craftsman valance', "name": '5½" Craftsman valance', "add": by_width(craftsman["B"]), "only": ["TW2", "TW238"]},
]}]

csw = swatches(names("K"), "Faux Wood and Composite Blinds", "composite")
comp_mats = [mat("K2", 'Traditions 2" composite', "Traditions", "GCB-K", names("K"), csw, min_w=12, max_w=66, min_h=12, max_h=72)]
comp_options = [{"key": "valance", "label": "Valance", "choices": [
    {"v": "mj", "label": '3" Majestic valance (included)', "name": "Majestic valance", "add": 0},
    {"v": "cl", "label": '3" Classic valance (included)', "name": "Classic valance", "add": 0},
]}]

def photos(slug_, folder, files):
    for n, f in enumerate(files, 1):
        subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, folder, f),
                        "--out", os.path.join(ROOT, f"src/assets/img/windows/{slug_}-{n}.jpg")], capture_output=True, check=True)
    return [f"/assets/img/windows/{slug_}-{n}.jpg" for n in range(1, len(files) + 1)]

DEPTH = "at least ¾ inch to partly recess the headrail, or about 2¾ inches for it to sit flush with the frame."
wimg = photos("graber-wood-blinds", "wood-blinds", ["graber-3030-wood-blinds-rs18-v1.jpeg", "graber-1847-wood-blinds-rs25-v1.jpeg",
              "wood-blind-2-inch-cordless-wand-tilt-po23-v3.jpeg", "GRW0916_YN110705CA.jpeg"])
cimg = photos("graber-composite-blinds", "composite-and-faux-wood-blinds", ["Graber-2922-Composite-Blinds-Shutters-RS17-V1.jpeg",
              "composite-blind-2-inch-cordless-wand-tilt-po23-v4.jpeg", "graber-composite-blinds-op18-v1.jpeg"])
products = [
    ({"slug": "graber-wood-blinds", "name": "Wood Blinds", "kind": "blind", "image": wimg[0], "images": wimg,
      "blurb": "North American hardwood slats in painted and stained finishes, from Traditions to hand-finished Elite and natural Cherry, Maple, and Walnut. Made to your measurements, cordless with a wand tilt, and finished with a matching wood valance.",
      "material_label": "Collection", "min_w": 12, "min_h": 12, "max_w": 84, "max_h": 86, "depth": DEPTH, "height_rule": "longest",
      "materials": wood_mats, "options": wood_options}, wood_grids),
    ({"slug": "graber-composite-blinds", "name": "Composite Blinds", "kind": "blind", "image": cimg[0], "images": cimg,
      "blurb": "Strong, moisture-resistant composite slats with the look of painted wood, a good fit for kitchens and bathrooms. Made to your measurements, cordless with a wand tilt, and finished with a matching valance.",
      "material_label": "Collection", "min_w": 12, "min_h": 12, "max_w": 66, "max_h": 72, "depth": DEPTH, "height_rule": "longest",
      "materials": comp_mats, "options": comp_options}, comp_grids),
]
os.makedirs(OUT, exist_ok=True)
for product, grids in products:
    json.dump({"product": product, "grids": grids}, open(os.path.join(OUT, product["slug"] + ".json"), "w"), indent=1, ensure_ascii=False)
    for m in product["materials"]:
        print(product["slug"], m["id"], m["label"], m["grid"], len(m["colors"]), "colors,", len(m["swatches"]), "swatches:", ", ".join(m["colors"]))
for k, g in {**wood_grids, **comp_grids}.items(): print(k, "widths", g["w"], "heights", g["h"])
print("No swatch:", ", ".join(missing) or "none")
