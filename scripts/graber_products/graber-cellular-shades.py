"""Builds the Graber cellular shades entry for src/_data/graber.json.

Reads the Graber Cellular Shades US price guide (Designer list, November 2026) with pdftotext,
the swatch index (swatch-index.csv from graberblinds.com/free-swatches), and the swatch pictures.

Usage: python3 graber-cellular-shades.py <price-list.pdf> <swatch folder> <photos folder>
Writes src/_data/graber.json (adds or replaces this product) and copies swatches and photos
into src/assets/img/graber/cellular/ and src/assets/img/windows/.

Online scope: standard cordless lift and cordless bottom up/top down only, up to 120" wide
(less for some fabrics with bottom up/top down) and 86" tall, Graber's cordless limits.
Bigger shades, motors, continuous loop, and specialty shapes stay with the in-home consultation.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
txt = subprocess.run(["pdftotext", "-layout", "-f", "34", "-l", "47", pdf, "-"], capture_output=True, text=True).stdout

# Price grids, groups A to J (the standard shades; K and later are Slide-Vue).
grids, group = {}, None
for line in txt.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m:
        group = m.group(1) if m.group(1) <= "J" else None
        if group: grids["GCS-" + group] = {"w": [24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 96, 108, 120], "h": [], "p": []}
        continue
    if "COLORS" in line: break
    m = re.match(r'\s+(\d+)" \([\d.]+\)\s+([\d ]+)$', line)
    if group and m:
        H, nums = int(m.group(1)), [int(x) for x in m.group(2).split()]
        if len(nums) != 18 or H > 90: continue   # tallest cordless shade is 86"
        g = grids["GCS-" + group]; g["h"].append(H); g["p"].append(nums[:14])   # widths to 120"
assert len(grids) == 10 and all(len(g["h"]) == 10 for g in grids.values()), {k: len(g["h"]) for k, g in grids.items()}

# Colors by fabric and cell size, from the price guide's color pages.
colors = txt[txt.index("COLORS"):]
mats, cur, grp = [], None, None
for line in colors.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: grp = m.group(1); continue
    s = line.strip()
    h = re.match(r'^([A-Z][A-Za-z ]+?) (\d )?(\d+/\d+)" (Single|Double) Cell\**$', s)
    if h and "," not in s:
        cur = {"fabric": h.group(1), "cell": ((h.group(2) or "") + h.group(3)).replace("1 1/4", "1 1/4"), "kind": h.group(4), "group": grp, "colors": []}
        mats.append(cur); continue
    if cur:
        for name, num in re.findall(r"([A-Z][A-Za-z&' ]+?)\s+(\d{4})\b", s):
            cur["colors"].append((name.strip(), num))
mats = [m for m in mats if m["group"] <= "J"]

# Swatch pictures and light levels from the swatch index (cellular line only).
sw = [r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Cellular Shades"]
# The website's swatch numbers do not always match the price guide's, and some cell sizes have no
# swatch pictures online, so match on fabric and color name: same cell size and same blackout or
# light-filtering version first, then the same fabric color in another cell size.
def base(c): return c.replace(" BO", "").replace(" LF", "")
def find_swatch(fabric, cell, name):
    bo = "Blackout" in fabric or fabric.split()[0] in ("Sanctuary", "Discovery")
    fab = fabric.replace(" Light Filtering", "").replace(" Blackout", "")
    cands = [r for r in sw if base(r["collection"]) == fab and r["name"].lower() == name.lower()]
    cands.sort(key=lambda r: (r["category"].split('"')[0] != cell, ("Blackout" in r["category"]) != bo))
    return cands[0] if cands else None
# Light level by fabric, from the price guide's fabric table.
def level_of(fabric):
    if "Blackout" in fabric or fabric in ("Sanctuary", "Discovery"): return "Blackout"
    if fabric in ("Simply Sheer", "Champagne Toast"): return "Sheer"
    if fabric in ("Kinsley Light Filtering", "Couture Light Filtering"): return "Semi Sheer"
    return "Light Filtering"

CELL = {"9/16": "9/16\"", "3/4": "3/4\"", "1/2": "1/2\"", "1 1/4": "1 1/4\""}
PRETTY = {"9/16": "⁹⁄₁₆\"", "3/4": "¾\"", "1/2": "½\"", "1 1/4": "1¼\""}
# Widest cordless bottom up/top down shade, from the price guide's size considerations (page 5).
def td_max(m):
    f, c = m["fabric"], m["cell"]
    if f == "Sanctuary" and c == "1/2": return 96
    if c == "9/16" and f == "Discovery": return 108
    if c == "1 1/4" and f != "Splendor": return 108
    if c == "3/4" and f in ("Champagne Toast", "Couture Light Filtering", "Couture Blackout", "Enchantment Blackout", "Infuse Blackout",
                            "Kinsley Light Filtering", "Kinsley Blackout", "Montage Blackout", "Prestige Blackout", "Sanctuary", "Scroll FR", "Valletta Blackout"): return 108
    return 120

out_sw = os.path.join(ROOT, "src/assets/img/graber/cellular")
os.makedirs(out_sw, exist_ok=True)
materials, missing = [], []
for i, m in enumerate(mats):
    level, cols, swatches = None, [], {}
    fabric = m["fabric"].replace(" Light Filtering", "").replace(" Blackout", "")
    for name, num in m["colors"]:
        r = find_swatch(m["fabric"], m["cell"], name)
        cols.append(name)
        if not r: missing.append(f'{m["fabric"]} {m["cell"]} {name} {num}'); continue
        slug = re.sub(r"[^a-z0-9]+", "-", f'{fabric}-{name}'.lower()).strip("-") + ".jpg"
        dest = os.path.join(out_sw, slug)
        if not os.path.exists(dest):
            subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
        swatches[name] = "/assets/img/graber/cellular/" + slug
    level = level_of(m["fabric"])
    materials.append({
        "id": "C" + str(i + 1), "label": f'{m["fabric"].replace(" Light Filtering", "")}, {PRETTY[m["cell"]]} {m["kind"].lower()} cell', "group": level,
        "grid": "GCS-" + m["group"], "colors": cols, "swatches": swatches, "td_max": td_max(m),
        **({"max_sqft": 50} if fabric == "Sanctuary" and m["cell"] == "1/2" else {}),   # 7,200 square inches
    })
order = ["Light Filtering", "Blackout", "Semi Sheer", "Sheer"]
materials.sort(key=lambda m: (order.index(m["group"]) if m["group"] in order else 9, m["grid"], m["label"]))

ids = lambda n: [m["id"] for m in materials if m["td_max"] == n]
product = {
    "slug": "graber-cellular-shades", "name": "Cellular Shades", "kind": "shade",
    "image": "/assets/img/windows/graber-cellular-shades-1.jpg",
    "images": [f"/assets/img/windows/graber-cellular-shades-{k}.jpg" for k in range(1, 5)],
    "blurb": "Honeycomb cells trap air to keep rooms warmer in winter and cooler in summer. Made to your measurements in sheer, light-filtering, or blackout fabrics, with a cordless lift.",
    "material_label": "Fabric", "min_w": 9, "min_h": 9, "max_w": 120, "max_h": 86,
    "depth": "about 1⅝ inches to partly recess the headrail, or about 2⅜ to 3⅜ inches (depending on the cell size) for it to sit flush with the frame.",
    "height_rule": "longest",
    "materials": materials,
    "options": [{"key": "lift", "label": "Lift", "choices": [
        {"v": "cl", "label": "Cordless lift (included)", "add": 0, "limit": {"w": 120, "h": 86}, "quiet": True},
        *[{"v": f"td{n}", "label": "Cordless top-down/bottom-up", "name": "top-down/bottom-up", "add": 110, "min_w": 15,
           "limit": {"w": n, "h": 86}, "only": ids(n)} for n in (96, 108, 120) if ids(n)],
    ]}],
}
for m in materials: del m["td_max"]

# Photos: room scenes from graberblinds.com, resized for the web.
picks = ["graber-1131-cellular-shades-rs22-v1.jpeg", "ggraber-0950-cellular-shades-rs22-v1.jpeg", "graber-3951-cellular-shades-rs22-v1-c.jpeg", "graber-0592-cellular-butd-rs24-v1.jpeg"]
for k, f in enumerate(picks, 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/graber-cellular-shades-{k}.jpg")], capture_output=True, check=True)

path = os.path.join(ROOT, "src/_data/graber.json")
data = json.load(open(path)) if os.path.exists(path) else {"source": "Graber Designer US list prices, November 2026", "products": [], "grids": {}, "valance": {}}
data["products"] = [p for p in data["products"] if p["slug"] != product["slug"]] + [product]
data["grids"].update(grids)
json.dump(data, open(path, "w"), indent=1)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors,", len(missing), "without a swatch picture")
for x in missing: print("  no swatch:", x)
for m in materials: print(" ", m["group"], "|", m["label"], "|", m["grid"], "|", len(m["colors"]))
