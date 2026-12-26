"""Builds the Graber faux wood blinds entry for src/_data/graber.json.

Sources (Designer US list prices):
  - Wood, Composite & Faux Wood Blinds price guide, November 2026: Lake Forest faux wood (groups O, P)
    and Lake Forest Premium woodgrain faux wood (groups M, N).
  - Foundations Cordless Faux Wood Blinds price guide, January 2026, and its color card.
  - swatch-index.csv and swatch pictures from graberblinds.com/free-swatches.

Usage: python3 graber-faux-wood-blinds.py <wood price list.pdf> <foundations price list.pdf>
         <foundations color card.pdf> <swatch folder> <photos folder>

Online scope: cordless lift with wand tilt (the only lift these come with), one blind per headrail.
Lake Forest: 17" (17½" for 2½" slats) to 96" wide, 12" to 96" tall, up to 49 square feet.
Foundations: 15½" to 96" wide (2½": 24½" to 84"), 24" to 72" tall (96" for three 2" colors).
"""
import csv, json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
wood_pdf, fnd_pdf, card_pdf, swdir, photodir = sys.argv[1:6]
text = lambda pdf: subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout

# Lake Forest grids: rows "H" (cm) p1 ... p16" for widths 24 ... 120; online widths stop at 96".
LF_W = [24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90, 96, 106, 116, 120]
wood = text(wood_pdf)
wood_prices = wood[:wood.index("Options Pricing")]
grids, group = {}, None
for line in wood_prices.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: group = m.group(1) if m.group(1) in "MNOP" else None; continue
    m = re.match(r'\s+(\d+)" \([\d.]+\)\s+([\d ]+)$', line)
    if group and m:
        nums = [int(x) for x in m.group(2).split()]
        if len(nums) != len(LF_W): continue
        g = grids.setdefault("GFW-" + group, {"w": LF_W[:13], "h": [], "p": []})
        if int(m.group(1)) not in g["h"]: g["h"].append(int(m.group(1))); g["p"].append(nums[:13])
assert all(len(grids["GFW-" + k]["h"]) == 16 for k in "MNOP"), {k: len(v["h"]) for k, v in grids.items()}

# Lake Forest colors (the color pages at the end of the guide).
colors_txt = wood[wood.rindex("PRICE GROUP M:"):]
lf_colors = {}
for k in "MNOP":
    seg = colors_txt[colors_txt.index(f"PRICE GROUP {k}:"):]
    seg = seg[seg.index("\n") + 1:]
    nxt = re.search(r"PRICE GROUP [A-Z]:|\*Classic valance", seg)
    seg = seg[:nxt.start()] if nxt else seg[:600]
    lf_colors[k] = [n.strip().rstrip("*") for n, _ in re.findall(r"([A-Z][A-Za-z ]+?\*?)\s+(\d{4})\b", seg)]
    lf_colors[k] = [c for c in lf_colors[k] if not c.startswith("Updated")]

# Foundations grids: widths 18 ... 96 (the 108" column is not offered), solid rows to 96", woodgrain to 72".
F_W = [18, 24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90, 96]
fnd = text(fnd_pdf)
fg, cur = {"S": [], "W": []}, None
for line in fnd.splitlines():
    if "PRICE CHART:" in line and "Solid" in line: cur = "S"
    elif "PRICE CHART:" in line and "Woodgrain" in line: cur = "W"
    elif "COLORS" in line: cur = None
    m = re.match(r'\s+(\d+)" \([\d.]+\)\s+([\d ]+)$', line)
    if cur and m:
        nums = [int(x) for x in m.group(2).split()]
        if len(nums) == len(F_W) and int(m.group(1)) not in [r[0] for r in fg[cur]]: fg[cur].append((int(m.group(1)), nums))
assert len(fg["S"]) == 11 and len(fg["W"]) == 7, (len(fg["S"]), len(fg["W"]))
grids["GFF-S"] = {"w": F_W, "h": [r[0] for r in fg["S"]], "p": [r[1] for r in fg["S"]]}
grids["GFF-W"] = {"w": F_W, "h": [r[0] for r in fg["W"]], "p": [r[1] for r in fg["W"]]}

# Swatches: Lake Forest from the website's swatch pictures; Foundations cropped from the color card.
out_sw = os.path.join(ROOT, "src/assets/img/graber/faux-wood")
os.makedirs(out_sw, exist_ok=True)
sw = [r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Faux Wood and Composite Blinds"]
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def web_swatch(name):
    r = next((x for x in sw if x["name"].lower() == name.lower()), None)
    if not r: return None
    dest = os.path.join(out_sw, slug(name) + ".jpg")
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/faux-wood/" + slug(name) + ".jpg"

CARD = [["Astral Fog", "Boreal Frost", "Arctic Cloud", "Arctic Cloud Textured", "Astral Fog Textured", "Stallion"],
        ["Evening Moonstone", "Raw Almond", "Kalmi Date", "Tamarind", "Burnt Pecan", "Milo"]]
from PIL import Image
tmp = tempfile.mkdtemp()
subprocess.run(["pdftoppm", "-r", "200", "-png", card_pdf, os.path.join(tmp, "card")], capture_output=True, check=True)
card = Image.open(os.path.join(tmp, "card-1.png")).convert("RGB")
k = 200 / 60   # swatch boxes measured on a 60 dpi render: columns start at x 68, 68 px apart; rows at y 445 and 530
card_sw = {}
for r, row in enumerate(CARD):
    for c, name in enumerate(row):
        x, y = 68 + 68 * c, 445 + 85 * r
        dest = os.path.join(out_sw, "foundations-" + slug(name) + ".jpg")
        card.crop((int((x + 6) * k), int((y + 6) * k), int((x + 44) * k), int((y + 44) * k))).resize((160, 160)).save(dest, quality=80)
        card_sw[name] = "/assets/img/graber/faux-wood/foundations-" + slug(name) + ".jpg"

def mat(id_, label, group, grid, colors, swatches, **lim):
    return {"id": id_, "label": label, "group": group, "grid": grid, "colors": colors,
            "swatches": {c: swatches[c] for c in colors if swatches.get(c)}, **lim}
lfs = {c: web_swatch(c) for k in "MNOP" for c in lf_colors[k]}
LF = dict(min_w=17, max_w=96, min_h=12, max_h=96, max_sqft=49)
materials = [
    mat("F2", 'Foundations 2" smooth', "Foundations (value line)", "GFF-S", ["Arctic Cloud", "Astral Fog", "Boreal Frost"], card_sw, min_w=15.5, max_w=96, min_h=24, max_h=96),
    mat("F2T", 'Foundations 2" textured', "Foundations (value line)", "GFF-S", ["Arctic Cloud Textured", "Astral Fog Textured"], card_sw, min_w=15.5, max_w=96, min_h=24, max_h=72),
    mat("F25", 'Foundations 2½" smooth', "Foundations (value line)", "GFF-S", ["Astral Fog", "Boreal Frost"], card_sw, min_w=24.5, max_w=84, min_h=36, max_h=72),
    mat("F2W", 'Foundations 2" woodgrain', "Foundations (value line)", "GFF-W", ["Stallion", "Evening Moonstone", "Raw Almond", "Kalmi Date", "Tamarind", "Burnt Pecan", "Milo"], card_sw, min_w=15.5, max_w=96, min_h=24, max_h=72),
    mat("LF2", 'Lake Forest 2" smooth and textured', "Lake Forest", "GFW-O", lf_colors["O"], lfs, **LF),
    mat("LF25", 'Lake Forest 2½" smooth and textured', "Lake Forest", "GFW-P", lf_colors["P"], lfs, **{**LF, "min_w": 17.5}),
    mat("LP2", 'Lake Forest Premium 2" woodgrain', "Lake Forest Premium", "GFW-M", lf_colors["M"], lfs, **LF),
    mat("LP25", 'Lake Forest Premium 2½" woodgrain', "Lake Forest Premium", "GFW-N", lf_colors["N"], lfs, **{**LF, "min_w": 17.5}),
]
F = ["F2", "F2T", "F25", "F2W"]; L = ["LF2", "LF25", "LP2", "LP25"]
product = {
    "slug": "graber-faux-wood-blinds", "name": "Faux Wood Blinds", "kind": "blind",
    "image": "/assets/img/windows/graber-faux-wood-blinds-1.jpg",
    "images": [f"/assets/img/windows/graber-faux-wood-blinds-{n}.jpg" for n in range(1, 5)],
    "blurb": "The look of painted or stained wood in a moisture-resistant blind that holds up in kitchens and bathrooms. Made to your measurements, cordless with a wand tilt, and finished with a matching valance.",
    "material_label": "Collection", "min_w": 15.5, "min_h": 12, "max_w": 96, "max_h": 96,
    "depth": "at least ¾ inch to partly recess the headrail, or about 2¾ inches (3½ inches for Foundations) for it to sit flush with the frame.",
    "height_rule": "longest",
    "materials": materials,
    "options": [{"key": "valance", "label": "Valance", "choices": [
        {"v": "dec", "label": '3¼" Decorative valance (included)', "name": "Decorative valance", "add": 0, "only": F},
        {"v": "sim", "label": '3¼" Simplicity valance (included)', "name": "Simplicity valance", "add": 0, "only": F},
        {"v": "mj", "label": '3" Majestic valance (included)', "name": "Majestic valance", "add": 0, "only": L},
        {"v": "cl", "label": '3" Classic valance (included)', "name": "Classic valance", "add": 0, "only": L},
    ]}],
}

for n, f in enumerate(["Graber-2738-Faux-Wood-Blinds-RS17-V1.jpeg", "graber-5630-faux-wood-blinds-rs22-v3.jpeg", "graber-2738-faux-wood-rs22-v3.jpeg", "graber-faux-wood-blinds-op18-v1.jpeg"], 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/graber-faux-wood-blinds-{n}.jpg")], capture_output=True, check=True)

path = os.path.join(ROOT, "src/_data/graber.json")
data = json.load(open(path))
data["products"] = [p for p in data["products"] if p["slug"] != product["slug"]] + [product]
data["grids"].update(grids)
json.dump(data, open(path, "w"), indent=1)
for m in materials: print(m["id"], m["label"], m["grid"], len(m["colors"]), "colors,", len(m["swatches"]), "swatches:", ", ".join(m["colors"]))
