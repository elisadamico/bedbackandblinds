"""Builds the Graber vertical blinds entry (product + grids) into scripts/graber_products/out/graber-vertical-blinds.json.

Sources (Designer US list prices):
  - Graber Vertical Blinds price guide, November 2026 (graber-designer-vertical-blinds-price-list-us.pdf).
  - swatch-index.csv and swatch pictures from graberblinds.com/free-swatches.

Usage: python3 graber-vertical-blinds.py <vertical price list.pdf> <swatch folder> <photos folder>

Online scope: price groups A to F (fabric, crown vinyl, and S-shaped vinyl vanes), One Touch wand control.
Base price is the Easy Track headrail (5" exact to 191" wide, 8 1/2" to 126" tall; the site uses 12" as the
shortest so the G-98 upgrade can share it). G-98 Ultra-Vue aluminum headrail is an upgrade priced as the
difference between its grid and the Easy Track grid (9" to 144" wide, up to 104" tall).
Left out: sheer verticals (groups G, H: outside mount only, Dauphine valance, own sizes), round-corner valances
(outside mount only, which the engine cannot enforce), cut-outs, Stay Clear channel panels for fabric,
bay and corner, angled headrails, projection brackets.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout

ET_W = [25, 38, 50, 63, 75, 85, 88, 100, 113, 120, 132, 144, 154, 164, 174, 184, 192]
G_W = ET_W[:12]
prices = txt[txt.index("PRICE GROUPS & OPTIONS PRICING"):txt.index("OPTIONS PRICING:")]
et, g98, val, group, head = {}, {}, {}, None, None
for line in prices.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: group = m.group(1) if m.group(1) in "ABCDEF" else None; continue
    if "G-71 Super-Vue" in line: head = "G"; continue
    if "Easy Track" in line: head = "E"; continue
    if not group: continue
    m = re.match(r"\s+(\d+) \([\d.]+\)\s+([\d ]+)$", line)
    if m:
        nums = [int(x) for x in m.group(2).split()]
        h = int(m.group(1))
        if head == "E" and len(nums) == len(ET_W) + 1: et.setdefault(group, []).append((h, nums[:len(ET_W)]))
        elif head == "G" and len(nums) == len(G_W) + 1: g98.setdefault(group, []).append((h, nums[:len(G_W)]))
        else: raise SystemExit(f"unexpected row {group} {head}: {line}")
        continue
    m = re.match(r"\s+Square-Corner(?: Valance)?\s+([\d ]+)$", line)
    if m and head == "E": val[group] = [int(x) for x in m.group(1).split()]
for k in "ABCDEF":
    assert [r[0] for r in et[k]] == [48, 60, 72, 84, 96, 108, 120, 126], (k, et[k])
    assert [r[0] for r in g98[k]] == [48, 60, 72, 84, 96, 104], (k, g98[k])
    assert len(val[k]) == 16, (k, val[k])
grids = {"GVB-" + k: {"w": ET_W, "h": [r[0] for r in et[k]], "p": [r[1] for r in et[k]]} for k in "ABCDEF"}

# G-98 upgrade: difference between the aluminum headrail grid and the Easy Track grid, cell by cell.
# Rules are listed row by row (height, then width) so the first rule that fits is the matching cell.
def g98_rules(k):
    rules = []
    for h, row in g98[k]:
        er = next(r for eh, r in et[k] if eh >= h)   # 104" falls in the Easy Track 108" row
        for i, w in enumerate(G_W):
            d = row[i] - er[i]
            assert d > 0, (k, h, w, d)
            rules.append([w, h, d])
    return rules

# Colors by collection (the color pages at the end of the guide).
colors_txt = txt[txt.rindex("COLORS"):]
colors_txt = colors_txt[:colors_txt.index("PRICE GROUP G:")]
coll, group, colls = None, None, []
for line in colors_txt.splitlines():
    m = re.search(r"PRICE GROUP ([A-Z]):", line)
    if m: group = m.group(1); coll = None; continue
    m = re.match(r"\s+(Fabric|Vinyl|Vinyl S-Shaped): ([A-Za-z ]+?)\s*[ø*∆]?\s*$", line)
    if m:
        coll = {"kind": m.group(1), "name": m.group(2).strip(), "group": group, "colors": []}
        colls.append(coll); continue
    if coll and not line.strip().startswith(("*", "ø", "∆")):
        coll["colors"] += [n.strip() for n, _ in re.findall(r"([A-Z][A-Za-zé ]+?)\s+(\d{4})\b", line)]
colls = [c for c in colls if c["colors"]]
FIX = {"Provalone": "Provolone"}   # spelling in the price list; the swatch index and Graber's site say Provolone (0391)
for c in colls: c["colors"] = [FIX.get(x, x) for x in c["colors"]]

# Swatches: match the website's pictures by collection and color name.
out_sw = os.path.join(ROOT, "src/assets/img/graber/vertical")
os.makedirs(out_sw, exist_ok=True)
sw = [r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Vertical Blinds"]
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower().replace("é", "e")).strip("-")
def sw_coll(name):   # "Linen (S-Shaped)" -> "Linen S"
    return name.replace(" (S-Shaped)", " S")
missing = []
def swatch(c, color):
    # Lake Forest vinyl vanes coordinate with Lake Forest faux wood blinds; reuse those swatch pictures.
    if c["name"] == "Lake Forest" and os.path.exists(os.path.join(ROOT, "src/assets/img/graber/faux-wood", slug(color) + ".jpg")):
        return "/assets/img/graber/faux-wood/" + slug(color) + ".jpg"
    r = next((x for x in sw if sw_coll(x["collection"]).lower() == c["name"].lower() and x["name"].lower() == color.lower()), None)
    if not r: missing.append(c["name"] + " " + color); return None
    name = slug(c["name"]) + "-" + slug(color) + ".jpg"
    dest = os.path.join(out_sw, name)
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/vertical/" + name

KIND = {"Fabric": "fabric", "Vinyl": "vinyl", "Vinyl S-Shaped": "S-shaped vinyl"}
materials = []
for c in colls:
    sws = {col: swatch(c, col) for col in c["colors"]}
    materials.append({"id": slug(c["name"]), "label": f'{c["name"]} ({KIND[c["kind"]]})',
                      "group": "Price group " + c["group"], "grid": "GVB-" + c["group"], "colors": c["colors"],
                      "swatches": {k: v for k, v in sws.items() if v},
                      "max_w": 191, "max_h": 126})   # the grid's last column is "up to 192", but Easy Track stops at 191"
by_group = {k: [m["id"] for m in materials if m["grid"] == "GVB-" + k] for k in "ABCDEF"}
assert len({m["id"] for m in materials}) == len(materials)

head_choices = [{"v": "et", "label": "Easy Track (included)", "name": "Easy Track headrail", "add": 0}]
head_choices += [{"v": "g98" + k.lower(), "label": "G-98 Ultra-Vue aluminum headrail, up to 144\" wide and 104\" tall",
                  "name": "G-98 Ultra-Vue headrail", "add": {"rules": g98_rules(k)}, "only": by_group[k],
                  "min_w": 9, "limit": {"w": 144, "h": 104}} for k in "ABCDEF"]
val_choices = [{"v": "n", "label": "No valance", "add": 0, "quiet": True}]
val_choices += [{"v": "sq" + k.lower(), "label": "Square-corner valance, up to 184\" wide", "name": "Square-corner valance",
                 "add": {"rules": [[w, 999, p] for w, p in zip(ET_W, val[k])]}, "only": by_group[k]} for k in "ABCDEF"]

product = {
    "slug": "graber-vertical-blinds", "name": "Vertical Blinds", "kind": "blind",
    "image": "/assets/img/windows/graber-vertical-blinds-1.jpg",
    "images": [f"/assets/img/windows/graber-vertical-blinds-{n}.jpg" for n in range(1, 5)],
    "blurb": "Vertical blinds for sliding doors and wide windows, in fabric, crown vinyl, or S-shaped vinyl vanes. One slim wand turns the vanes and draws the blind open, with no cords to tangle.",
    "material_label": "Vane collection",
    "min_w": 5, "min_h": 12, "max_w": 191, "max_h": 126,
    "depth": "at least 1⅜ inches (2⅜ inches for the G-98 headrail). For the headrail to sit flush with the frame: 2¼ inches (2 11/16 inches for G-98), or 3½ inches with a valance (4⅝ inches for G-98).",
    "height_rule": "shortest",
    "materials": materials,
    "options": [
        {"key": "stack", "label": "Opens to", "choices": [
            {"v": "l", "label": "Left (vanes stack on the left)", "name": "Stacks left", "add": 0},
            {"v": "r", "label": "Right (vanes stack on the right)", "name": "Stacks right", "add": 0},
            {"v": "s", "label": "Split (opens from the center to both sides)", "name": "Split stack", "add": 48, "min_w": 12.875},
        ]},
        {"key": "ctrl", "label": "Control", "choices": [
            {"v": "wand", "label": "One Touch wand (included)", "name": "One Touch wand", "add": 0},
        ]},
        {"key": "head", "label": "Headrail", "choices": head_choices},
        {"key": "val", "label": "Valance", "choices": val_choices},
    ],
}

for n, f in enumerate(["graber-0170-vertical-blinds-rs22-v1.jpeg", "graber-0170-vertical-blinds-rs22-v2.jpeg",
                       "graber-vertical-one-touch-wand-control-op18-v1.jpeg", "vertical-blinds-s-shape-po18-v1.jpeg"], 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/graber-vertical-blinds-{n}.jpg")], capture_output=True, check=True)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(out, exist_ok=True)
json.dump({"product": product, "grids": grids}, open(os.path.join(out, "graber-vertical-blinds.json"), "w"), indent=1, ensure_ascii=False)
for m in materials: print(m["id"], m["label"], m["grid"], len(m["colors"]), "colors,", len(m["swatches"]), "swatches:", ", ".join(m["colors"]))
print("No swatch:", ", ".join(missing) or "none")
