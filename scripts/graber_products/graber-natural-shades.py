"""Builds the Graber natural (woven wood) shades entry.

Sources (Designer US list prices):
  - Graber Natural Shades and Drapes US price guide, "Designer US List, Effective November 2026"
    (price pages updated 11/4/2026): price groups A to G (Standard Roman and Old Style Roman),
    liner surcharges, options pricing, color pages, fabric weights (pages 4-5), cordless size chart (page 9).
  - swatch-index.csv and swatch pictures from graberblinds.com/free-swatches.

Usage: python3 graber-natural-shades.py <price list.pdf> <swatch folder> <photos folder>
Writes scripts/graber_products/out/graber-natural-shades.json ({"product", "grids"}) and copies
swatches into src/assets/img/graber/natural/ and photos into src/assets/img/windows/.

Online scope: Standard Roman and Old Style Roman with the cordless lift (a $110 surcharge; every lift
costs extra, and cordless is the only one offered here), one shade per headrail, up to 96" wide
(the material width) and 86" tall (Graber does not supply fabric for taller cordless shades).
Cordless size limits depend on fabric weight and liner (page 9, standard headrail):
  W < 30": a height limit; 30" to 96": a square-foot limit. These go on the liner choices as caps.
Left out: Looped Roman (no cordless lift), continuous loop and motors, multiple shades on one
headrail, cut-outs, angled tops, edge banding, premiere and deco-trim valances, valance liners,
and the four fabrics that require edge banding (Hadley, Kelton, Olympia, Paralian).
"""
import csv, json, math, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
start = txt.index("Designer US List")

# Price grids: the Standard Roman and Old Style Roman chart of groups A to G, widths to 96" (one
# shade per headrail) and heights to 96" (the row that covers 84" to 86").
W_ALL = [24, 30, 36, 42, 48, 60, 72, 84, 96, 108, 120, 144]
NW = W_ALL.index(96) + 1
grids, liners, group, section = {}, {}, None, None
for line in txt[start:txt.index("Options Pricing", start)].splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: group = m.group(1) if m.group(1) <= "G" else None; section = None; continue
    if not group: continue
    if "Standard Roman and Old Style Roman" in line: section = "std"; continue
    if "Looped Roman" in line: section = "loop"; continue
    if section != "std": continue
    m = re.match(r'\s+(\d+)" \([\d.]+\)\s+([\d ]+)$', line)
    if m:
        H, nums = int(m.group(1)), [int(x) for x in m.group(2).split()]
        assert len(nums) == len(W_ALL), line
        g = grids.setdefault("GNS-" + group, {"w": W_ALL[:NW], "h": [], "p": []})
        if H <= 96 and H not in g["h"]: g["h"].append(H); g["p"].append(nums[:NW])
        continue
    m = re.match(r"\s+(Privacy Liner|Room-Darkening Liner)\s+([\d ]+)$", line)
    if m:
        nums = [int(x) for x in m.group(2).split()]
        assert len(nums) == len(W_ALL), line
        liners.setdefault(m.group(1), {})[group] = nums[:NW]
assert sorted(grids) == ["GNS-" + k for k in "ABCDEFG"] and all(g["h"] == [36, 42, 48, 54, 60, 66, 72, 84, 96] for g in grids.values()), {k: g["h"] for k, g in grids.items()}
# Liner charges are the same in every group, so one set of rules serves all fabrics.
for kind, by_group in liners.items():
    assert len(by_group) == 7 and len({tuple(v) for v in by_group.values()}) == 1, kind
LINER = {k: list(v.values())[0] for k, v in liners.items()}

# Options pricing (page 9 of the price pages).
opts = txt[txt.index("Options Pricing", start):]
CORDLESS = int(re.search(r"Cordless Lift\s+(\d+)", opts).group(1))
VAL9 = int(re.search(r'9" \(22\.9 cm\)\s+(\d+) No charge for continuous', opts).group(1))

# Colors by style, from the color pages (groups A to G).
colors_txt = txt[txt.index("COLORS", start):]
colors_txt = colors_txt[:colors_txt.index("PRICE GROUP H:")]
styles, grp, cur = {}, None, None
for line in colors_txt.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: grp = m.group(1); continue
    s = line.strip()
    if not s or "," in s or s == "COLORS" or s.startswith(("Updated", "Graber", "Designer")): continue
    found = re.findall(r"([A-Z][A-Za-z' ]+?)\s+(\d{5})\b", s)
    if found:
        styles[cur]["colors"] += [n.strip() for n, _ in found]
    elif re.fullmatch(r"[A-Z][A-Za-z]+( [A-Z][A-Za-z]+| II)?", s):
        cur = s; styles[cur] = {"group": grp, "colors": []}

# Fabric weight (Light, Medium, Heavy) from Material Styles and Information, pages 4-5.
WEIGHT = {"Bayport": "L", "Beachfront": "L", "Berwick": "L", "Bellamy": "M", "Boardwalk": "M", "Brooklyn": "H",
          "Cameron": "L", "Cherish": "L", "Denver": "H", "Hadley": "L", "Inan": "H", "Interlude": "L", "Kelton": "L",
          "Lipo": "H", "Merino": "M", "Moniz": "H", "Olympia": "L", "Oxford": "L", "Purcell": "L", "Paralian": "L",
          "Revelry": "H", "Reminisce": "H", "Rowen": "L", "Saterra": "L", "Sarto": "M", "Seasons": "M", "Selene": "L",
          "Serenity": "H", "Stateside": "H", "Tatum": "L", "Terrestrial": "L", "Toushan II": "H", "Ventura": "L",
          "Verity": "L", "Wild Haven": "L", "Zishan": "L"}
BANDING_REQUIRED = {"Hadley", "Kelton", "Olympia", "Paralian"}   # pages 4-5 and 11
assert set(styles) <= set(WEIGHT), set(styles) - set(WEIGHT)

# Cordless size limits, standard headrail (page 9): (height limit under 30" wide, square feet from 30" to 96").
CORDLESS_LIMITS = {
    ("L", "n"): (85, 58), ("L", "p"): (80, 52), ("L", "rd"): (78, 50),
    ("M", "n"): (82, 48), ("M", "p"): (78, 44.5), ("M", "rd"): (75, 44),
    ("H", "n"): (70, 36), ("H", "p"): (64, 36), ("H", "rd"): (64, 36),
}
MAX_H, MAX_W = 86, 96
def caps(short_h, sqft):
    """[[width up to, tallest height], ...]: under 30" wide the height limit; from 30" the square-foot limit
    (and never over 86"), in half-inch height steps, rounded down so every size allowed is within Graber's limit."""
    out, area, h = [[29.875, short_h]], sqft * 144, MAX_H
    while True:
        w = min(MAX_W, math.floor(area / h * 8) / 8)
        if w >= 30 and w > out[-1][0]: out.append([w, h])
        if w >= MAX_W: return out
        h -= 0.5

# Swatches, matched on style and color name (the website spells a few names differently).
out_sw = os.path.join(ROOT, "src/assets/img/graber/natural")
os.makedirs(out_sw, exist_ok=True)
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("grey", "gray"))
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
sw = {(norm(r["collection"]), norm(r["name"])): r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Natural Shades"}
missing = []
def swatch(style, color):
    r = sw.get((norm(style), norm(color)))
    if not r: missing.append(f"{style} {color}"); return None
    name = slug(f"{style}-{color}") + ".jpg"
    dest = os.path.join(out_sw, name)
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/natural/" + name

def mid(name):
    return name.replace(" II", "2").replace(" ", "")[:3].upper() + ("2" if name.endswith(" II") else "")
materials = []
for name in sorted(styles, key=lambda s: (styles[s]["group"], s)):
    if name in BANDING_REQUIRED: continue
    st = styles[name]
    materials.append({"id": mid(name), "label": name, "group": "Price group " + st["group"], "grid": "GNS-" + st["group"],
                      "colors": st["colors"], "swatches": {c: u for c in st["colors"] if (u := swatch(name, c))},
                      "min_w": 18.5, "max_w": MAX_W, "min_h": 12, "max_h": MAX_H, "weight": WEIGHT[name]})
assert len({m["id"] for m in materials}) == len(materials)

# Liner choices, one set per fabric weight (the cordless limits differ), each with its liner color.
LINER_COLORS = ["Snow White", "Sand", "Taupe", "Cocoa", "Seal"]   # page 11
rules = lambda row: [[w, MAX_H, p] for w, p in zip(W_ALL[:NW], row)]
liner_choices = []
for wt in "LMH":
    ids = [m["id"] for m in materials if m["weight"] == wt]
    if not ids: continue
    liner_choices.append({"v": "n" + wt, "label": "No liner", "add": 0, "quiet": True, "only": ids, "caps": caps(*CORDLESS_LIMITS[(wt, "n")])})
    for kind, key, label in (("p", "Privacy Liner", "Privacy liner"), ("rd", "Room-Darkening Liner", "Room-darkening liner")):
        for c in LINER_COLORS:
            liner_choices.append({"v": kind + wt + slug(c).replace("-", "")[:5], "label": f"{label}, {c}", "add": {"rules": rules(LINER[key])},
                                  "only": ids, "caps": caps(*CORDLESS_LIMITS[(wt, kind)])})
assert len({c["v"] for c in liner_choices}) == len(liner_choices)
for m in materials: del m["weight"]

product = {
    "slug": "graber-natural-shades", "name": "Natural Shades", "kind": "shade",
    "image": "/assets/img/windows/graber-natural-shades-1.jpg",
    "images": [f"/assets/img/windows/graber-natural-shades-{k}.jpg" for k in range(1, 5)],
    "blurb": "Woven from bamboo, reeds, grasses, and jute for natural color and texture. Made to your measurements with a cordless lift and a matching 6-inch valance. Add a privacy or room-darkening liner for more privacy.",
    "material_label": "Weave", "min_w": 18.5, "min_h": 12, "max_w": MAX_W, "max_h": MAX_H,
    "depth": "at least ¾ inch to partly recess the headrail, or about 3³⁄₁₆ inches for it to sit flush with the frame.",
    "height_rule": "longest",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": [{"v": "cd", "label": "Cordless lift", "name": "cordless lift", "add": CORDLESS}]},
        {"key": "style", "label": "Style", "choices": [
            {"v": "std", "label": "Standard Roman", "name": "Standard Roman", "add": 0},
            {"v": "old", "label": "Old Style Roman", "name": "Old Style Roman", "add": 0}]},
        {"key": "liner", "label": "Liner", "choices": liner_choices},
        {"key": "valance", "label": "Valance", "choices": [
            {"v": "v6", "label": "6-inch valance (included)", "add": 0, "quiet": True},
            {"v": "v9", "label": "9-inch valance", "name": "9-inch valance", "add": VAL9},
            {"v": "nv", "label": "No valance (headrail shows)", "name": "no valance", "add": 0}]},
    ],
}

# Photos: room scenes and a product shot from graberblinds.com, resized for the web.
picks = ["graber-60771-natural-shades-rs21-v1.jpeg", "graber-81748-natural-shades-drapes-rs21-V2.jpeg",
         "graber-15962-natural-shades-rs21-v3.jpeg", "NS-Standard-Cordless-No-Liner.jpeg"]
for k, f in enumerate(picks, 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/graber-natural-shades-{k}.jpg")], capture_output=True, check=True)

out = os.path.join(ROOT, "scripts/graber_products/out")
os.makedirs(out, exist_ok=True)
json.dump({"product": product, "grids": grids}, open(os.path.join(out, "graber-natural-shades.json"), "w"), indent=1, ensure_ascii=False)
print(len(materials), "weaves,", sum(len(m["colors"]) for m in materials), "colors,", len(missing), "without a swatch picture")
for x in missing: print("  no swatch:", x)
for m in materials: print(" ", m["id"], m["label"], m["grid"], WEIGHT[m["label"]], len(m["colors"]), ", ".join(m["colors"]))
print("cordless", CORDLESS, "9-inch valance", VAL9, "liners", LINER)
