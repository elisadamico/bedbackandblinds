"""Builds the Graber Classic Roman shades entry.

Sources (Designer US list prices):
  - Graber Classic Roman Shades US price guide, "Designer US List, Effective November 2026"
    (price pages updated 11/4/2026): price groups A to E (flat and looped styles), options pricing,
    color pages, fabric table (page 3), cordless size considerations and depth (page 4).
  - swatch-index.csv and swatch pictures from graberblinds.com/free-swatches.

Usage: python3 graber-classic-roman-shades.py <price list.pdf> <swatch folder> <photos folder>
Writes scripts/graber_products/out/graber-classic-roman-shades.json ({"product", "grids"}) and copies
swatches into src/assets/img/graber/roman/ and photos into src/assets/img/windows/.

Online scope: flat and looped styles with the cordless lift (a $137 surcharge; every lift costs extra,
and cordless is the only one offered here), one shade per headrail. Cordless limits (page 4): 18" to the
fabric width (72", Villanelle 70", Orrin 76") and 18" to 86" tall. The grids hold flat-style prices;
the looped style adds the difference between the two charts, cell by cell, as size rules.
Left out: continuous loop and motors, multiple shades on one headrail, valance trim, bead and gimp trim,
wood cornices, and Fresco and Tailored Roman (no price lists).
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
start = txt.index("Designer US List")
end = txt.index("Options Pricing", start)

# Price grids by group and style. Widths to 84" (the column that covers Orrin's 76"), heights to 90"
# (the row that covers 84" to 86").
W_ALL = [18, 24, 31, 36, 42, 48, 54, 60, 66, 72, 84, 96, 108, 120, 132, 144, 174, 192]
NW = W_ALL.index(84) + 1
MAX_H = 86
charts, group, style = {}, None, None
for line in txt[start:end].splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: group, style = m.group(1), None; continue
    if line.strip() == "Flat Style": style = "flat"; continue
    if line.strip() == "Looped Style": style = "loop"; continue
    m = re.match(r'\s+(\d+)"? \([\d.]+\)\s+([\d ]+)$', line)
    if group and style and m:
        H, nums = int(m.group(1)), [int(x) for x in m.group(2).split()]
        assert len(nums) == len(W_ALL), line
        c = charts.setdefault((group, style), {"h": [], "p": []})
        if H <= 90 and H not in c["h"]: c["h"].append(H); c["p"].append(nums[:NW])
HS = [36, 42, 48, 54, 60, 66, 72, 78, 84, 90]
assert sorted(charts) == [(g, s) for g in "ABCDE" for s in ("flat", "loop")] and all(c["h"] == HS for c in charts.values()), {k: c["h"] for k, c in charts.items()}
grids = {"GRM-" + g: {"w": W_ALL[:NW], "h": HS, "p": charts[(g, "flat")]["p"]} for g in "ABCDE"}
# Looped minus flat, as [width up to, height up to, $] rules (first rule that fits: by width, then height).
def loop_rules(g):
    f, l = charts[(g, "flat")]["p"], charts[(g, "loop")]["p"]
    return [[w, (h if h < 90 else MAX_H), l[i][j] - f[i][j]] for j, w in enumerate(W_ALL[:NW]) for i, h in enumerate(HS)]

opts = txt[end:]
CORDLESS = int(re.search(r"Cordless Lift\s+(\d+)", opts).group(1))

# Colors by fabric, from the color pages.
colors_txt = opts[opts.index("Designer US List"):]
fabrics, grp, cur = {}, None, None
for line in colors_txt.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: grp = m.group(1); continue
    s = line.strip()
    if not s or "," in s or s.startswith(("Updated", "Graber", "Designer", "*")): continue
    found = re.findall(r"([A-Z][A-Za-z' ]+?)\s+(\d{4})\b", s)
    if found:
        fabrics[cur]["colors"] += [n.strip() for n, _ in found]
    elif re.fullmatch(r"[A-Z][A-Za-z]+( II)?\*?", s):
        cur = s.rstrip("*"); fabrics[cur] = {"group": grp, "colors": []}

# Fabric width and light control (page 3). Cordless shades go up to the fabric width.
FABRIC_W = {"Orrin": 76, "Villanelle": 70}
LIGHT = {"Orrin": "Sheer", "Suburban": "Room Darkening", "Watford II": "Room Darkening"}

# Swatches, matched on fabric and color name.
out_sw = os.path.join(ROOT, "src/assets/img/graber/roman")
os.makedirs(out_sw, exist_ok=True)
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("grey", "gray"))
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
# Classic Roman rows first; the sliding panel line uses the same Roman fabrics and fills a few gaps.
rows = list(csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))))
sw = {}
for r in [r for r in rows if r["category"] == "Roman Shades Fabrics"] + [r for r in rows if r["line"] == "Classic Roman Shades"]:
    sw[(norm(r["collection"]), norm(r["name"]))] = r
missing = []
def swatch(fabric, color):
    r = sw.get((norm(fabric), norm(color)))
    if not r: missing.append(f"{fabric} {color}"); return None
    name = slug(f"{fabric}-{color}") + ".jpg"
    dest = os.path.join(out_sw, name)
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/roman/" + name

def mid(name):
    return name.replace(" II", "").replace(" ", "")[:4].upper() + ("2" if name.endswith(" II") else "")
order = ["Light Filtering", "Room Darkening", "Sheer"]
materials = []
for name in sorted(fabrics, key=lambda f: (order.index(LIGHT.get(f, "Light Filtering")), fabrics[f]["group"], f)):
    fb = fabrics[name]
    materials.append({"id": mid(name), "label": name, "group": LIGHT.get(name, "Light Filtering"), "grid": "GRM-" + fb["group"],
                      "colors": fb["colors"], "swatches": {c: u for c in fb["colors"] if (u := swatch(name, c))},
                      "min_w": 18, "max_w": FABRIC_W.get(name, 72), "min_h": 18, "max_h": MAX_H})
assert len({m["id"] for m in materials}) == len(materials)

product = {
    "slug": "graber-classic-roman-shades", "name": "Classic Roman Shades", "kind": "shade",
    "image": "/assets/img/windows/graber-classic-roman-shades-1.jpg",
    "images": [f"/assets/img/windows/graber-classic-roman-shades-{k}.jpg" for k in range(1, 5)],
    "blurb": "Soft fabric shades that fold into neat panels as they rise, in flat or looped styles. Made to your measurements in light-filtering, room-darkening, or sheer fabrics, with a cordless lift and a matching fabric valance.",
    "material_label": "Fabric", "min_w": 18, "min_h": 18, "max_w": 76, "max_h": MAX_H,
    "depth": "at least ⅝ inch to partly recess the headrail, or about 2⅜ inches for it to sit flush with the frame. Looped shades still stand out about 1 inch into the room.",
    "height_rule": "longest",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": [{"v": "cd", "label": "Cordless lift", "name": "cordless lift", "add": CORDLESS}]},
        {"key": "style", "label": "Style", "choices": [
            {"v": "flat", "label": "Flat folds", "name": "flat style", "add": 0},
            *[{"v": "loop" + g, "label": "Looped folds", "name": "looped style", "add": {"rules": loop_rules(g)},
               "only": [m["id"] for m in materials if m["grid"] == "GRM-" + g]} for g in "ABCDE"]]},
        {"key": "valance", "label": "Valance", "choices": [
            {"v": "fv", "label": "Fabric valance (included)", "add": 0, "quiet": True},
            {"v": "nv", "label": "No valance (headrail shows)", "name": "no valance", "add": 0}]},
    ],
}

# Photos: room scenes and a product shot from graberblinds.com, resized for the web.
picks = ["graber-3631-classic-roman-shade-rs22-v2.jpeg", "graber-3990-classic-roman-shades-rs22-v1.jpeg",
         "graber-3406-classic-roman-shade-rs22-v2.jpeg", "classic-roman-classic-flat-po21-v1.jpg"]
for k, f in enumerate(picks, 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/graber-classic-roman-shades-{k}.jpg")], capture_output=True, check=True)

out = os.path.join(ROOT, "scripts/graber_products/out")
os.makedirs(out, exist_ok=True)
json.dump({"product": product, "grids": grids}, open(os.path.join(out, "graber-classic-roman-shades.json"), "w"), indent=1, ensure_ascii=False)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors,", len(missing), "without a swatch picture")
for x in missing: print("  no swatch:", x)
for m in materials: print(" ", m["id"], m["label"], m["group"], m["grid"], m["max_w"], len(m["colors"]), ", ".join(m["colors"]))
print("cordless", CORDLESS)
