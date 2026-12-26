"""Builds the Graber aluminum blinds entry. Writes scripts/graber_products/out/graber-aluminum-blinds.json
({"product": ..., "grids": ...}) for merging into src/_data/graber.json.

Source: Graber Aluminum Blinds Price Guide, November 2026 (graber-designer-horizontal-aluminum-blinds-price-list-us.pdf).
Note: the price pages of this file are headed "Dealer US List — Effective November 2026", not "Designer US List".
Swatches: swatch-index.csv and swatch pictures from graberblinds.com/free-swatches.

Usage: python3 graber-aluminum-blinds.py <aluminum price list.pdf> <swatch folder> <photos folder>

Online scope: cordless lift with wand tilt (the only lift this list prices), one blind per headrail.
  1/2" Supreme Micro (group A):  18" to 84" wide, 12" to 96" tall.
  1" Supreme (group C), 1" Classics (group D):  18" to 96" wide, 12" to 96" tall.
  2" Grandeur (group F):  17" to 84" wide, 24" to 84" tall.
Premium colors add 10% to the grid price; they are separate materials whose grids are the base grid x 1.1.
Left out: tilt only, multiple blinds on one headrail, specialty shapes and skylights (groups G to L), cut-outs,
multi-colored striped blinds, ring tilt and sky poles, side mount brackets, projection brackets, reversed controls.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
pdf, swdir, photodir = sys.argv[1:4]
SLUG = "graber-aluminum-blinds"
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
assert "Effective November 2026" in txt

# ---- Price grids (groups A, C, D, F). Rows: 'H" (cm)  p1 ... p14'; long rows wrap onto a numbers-only line.
COLS = {"A": [24, 30, 36, 42, 48, 54, 60, 72, 84, 96, 108, 120, 132, 143.75],
        "C": [24, 30, 36, 42, 48, 54, 60, 72, 84, 96, 108, 120, 132, 143.75],
        "D": [24, 30, 36, 42, 48, 54, 60, 72, 84, 96, 108, 120, 132, 143.75],
        "F": [24, 30, 36, 42, 48, 54, 60, 72, 84, 96, 108, 120, 132, 142]}
MAX = {"A": (84, 96), "C": (96, 96), "D": (96, 96), "F": (84, 84)}   # cordless single-blind max W x H
prices = txt[txt.index("PRICE GROUPS & OPTIONS PRICING"):txt.index("PRICE GROUP G:")]
raw, group, pending = {}, None, None
for line in prices.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: group = m.group(1) if m.group(1) in COLS else None; pending = None; continue
    if not group: continue
    m = re.match(r'\s+(\d+)"? \([\d.]+\)\s+([\d ]+)$', line)
    if m:
        pending = [int(m.group(1)), [int(x) for x in m.group(2).split()]]
        raw.setdefault(group, []).append(pending)
    elif pending and re.match(r"\s+[\d ]+$", line) and len(pending[1]) < len(COLS[group]):
        pending[1] += [int(x) for x in line.split()]
grids = {}
for k, rows in raw.items():
    assert all(len(r[1]) == len(COLS[k]) for r in rows), (k, [len(r[1]) for r in rows])
    mw, mh = MAX[k]
    wi = [i for i, w in enumerate(COLS[k]) if w <= mw]
    keep = [r for r in rows if r[0] <= mh]
    g = {"w": [COLS[k][i] for i in wi], "h": [r[0] for r in keep], "p": [[r[1][i] for i in wi] for r in keep]}
    assert g["w"][-1] == mw and g["h"][-1] == mh, (k, g["w"], g["h"])
    grids["GAL-" + k] = g
    grids["GAL-" + k + "P"] = {"w": g["w"], "h": g["h"], "p": [[round(p * 1.1, 2) for p in row] for row in g["p"]]}
assert set(raw) == set(COLS)

# ---- Colors (the color pages). "*" marks a premium color.
colors_txt = txt[txt.index("COLORS"):]
def colors_for(k):
    seg = colors_txt[colors_txt.index(f"PRICE GROUP {k}:"):]
    seg = seg[seg.index("\n") + 1:]
    seg = seg[:seg.index("*Premium color")]
    out = []
    for name, num in re.findall(r"([A-Z][A-Za-z. ]+?\*?)†?\s+(\d{3}P?)\b", seg):
        name = name.strip()
        prem = name.endswith("*")
        name = name.rstrip("*").replace("Perf. Brushed Alum.", "Perforated Brushed Aluminum")
        out.append((name, num, prem))
    return out
COL = {k: colors_for(k) for k in COLS}
assert [len(COL[k]) for k in "ACDF"] == [20, 52, 48, 22], [len(COL[k]) for k in "ACDF"]

# ---- Swatches: match by name (ignoring " - NEW" and similar), then by color number.
out_sw = os.path.join(ROOT, "src/assets/img/graber/aluminum")
os.makedirs(out_sw, exist_ok=True)
sw = [r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Aluminum Blinds"]
base = lambda s: re.sub(r"\s*-\s*(NEW|Swatches Currently Delayed)$", "", s).strip().lower()
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
missing = []
def swatch(name, num):
    r = next((x for x in sw if base(x["name"]) == name.lower()), None) or next((x for x in sw if x["number"] == num), None)
    if not r: missing.append(name); return None
    dest = os.path.join(out_sw, slug(name) + ".jpg")
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]),
                        "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/aluminum/" + slug(name) + ".jpg"
SW = {n: swatch(n, num) for k in COLS for n, num, _ in COL[k]}

def mat(id_, label, group, grid, k, premium, **lim):
    colors = sorted(n for n, _, p in COL[k] if p == premium)
    return {"id": id_, "label": label, "group": group, "grid": grid, "colors": colors,
            "swatches": {c: SW[c] for c in colors if SW.get(c)}, **lim}
MICRO = dict(min_w=18, max_w=84, min_h=12, max_h=96)
ONE = dict(min_w=18, max_w=96, min_h=12, max_h=96)
TWO = dict(min_w=17, max_w=84, min_h=24, max_h=84)
materials = [
    mat("M", '½" Supreme Micro', '½" Supreme Micro', "GAL-A", "A", False, **MICRO),
    mat("MP", '½" Supreme Micro, premium colors', '½" Supreme Micro', "GAL-AP", "A", True, **MICRO),
    mat("S", '1" Supreme', '1" Supreme', "GAL-C", "C", False, **ONE),
    mat("SP", '1" Supreme, premium colors', '1" Supreme', "GAL-CP", "C", True, **ONE),
    mat("C", '1" Classics', '1" Classics', "GAL-D", "D", False, **ONE),
    mat("CP", '1" Classics, premium colors', '1" Classics', "GAL-DP", "D", True, **ONE),
    mat("G", '2" Grandeur', '2" Grandeur', "GAL-F", "F", False, **TWO),
    mat("GP", '2" Grandeur, premium colors', '2" Grandeur', "GAL-FP", "F", True, **TWO),
]
product = {
    "slug": SLUG, "name": "Aluminum Blinds", "kind": "blind",
    "image": f"/assets/img/windows/{SLUG}-1.jpg",
    "images": [f"/assets/img/windows/{SLUG}-{n}.jpg" for n in range(1, 5)],
    "blurb": "Slim metal slats in ½, 1, or 2 inch widths that resist dust, stains, and moisture, in dozens of colors. Made to your measurements, cordless with a wand tilt.",
    "material_label": "Style", "min_w": 17, "min_h": 12, "max_w": 96, "max_h": 96,
    "depth": "at least ¾ inch to partly recess the headrail, or about 1¾ to 2⅜ inches (depending on the style) for it to sit flush with the frame.",
    "height_rule": "longest",
    "materials": materials,
    "options": [
        {"key": "valance", "label": "Valance", "choices": [
            {"v": "none", "label": "Slim headrail, no valance needed (included)", "name": "No valance", "add": 0, "quiet": True, "only": ["M", "MP", "S", "SP"]},
            {"v": "two", "label": "Two-slat valance (included)", "name": "Two-slat valance", "add": 0, "only": ["C", "CP"]},
            {"v": "chan", "label": "Channel valance (included)", "name": "Channel valance", "add": 0, "only": ["G", "GP"]},
        ]},
        {"key": "slats", "label": "Slats", "choices": [
            {"v": "std", "label": "Standard slats", "add": 0, "quiet": True},
            {"v": "inv", "label": "Inverted slats, for more daylight", "name": "Inverted slats", "add": 22, "only": ["S", "SP", "C", "CP", "G", "GP"]},
        ]},
    ],
}

for n, f in enumerate(["graber-752-aluminum-horizontal-blinds-rs20-v1.jpeg", "graber-760-aluminum-horizontal-blinds-rs20-v1.jpeg",
                       "bali-006-aluminum-horizontal-blinds-rs20-v1.jpeg", "horizontal-aluminum-blinds-one-inch-po18-v1.jpeg"], 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/{SLUG}-{n}.jpg")], capture_output=True, check=True)

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
json.dump({"product": product, "grids": grids}, open(os.path.join(HERE, "out", SLUG + ".json"), "w"), indent=1, ensure_ascii=False)
for m in materials: print(m["id"], m["label"], m["grid"], len(m["colors"]), "colors,", len(m["swatches"]), "swatches:", ", ".join(m["colors"]))
print("No swatch:", sorted(set(missing)) or "none")
