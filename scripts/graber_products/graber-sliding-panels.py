"""Builds the Graber sliding panels entry (product + grids) into scripts/graber_products/out/graber-sliding-panels.json.

Sources (Designer US list prices):
  - Graber Panel Accents Sliding Panels price guide, November 2026 (graber-designer-sliding-panels-price-list-us.pdf).
  - swatch-index.csv and swatch pictures from graberblinds.com/free-swatches (line "Sliding Panels").

Usage: python3 graber-sliding-panels.py <sliding panels price list.pdf> <swatch folder> <photos folder>

Online scope: price groups A to M (roller, solar, and Roman fabrics in A to F; natural weaves in G to M), wand
control (the only control Graber lists, included). Price is the grid price by width and height; the stack
direction and the number of panels (tracks) are no charge, so they are one combined choice whose width range
comes from Graber's panel configuration chart (single stack: 2 tracks 18-92", 3 tracks 18-136", 4 tracks 20-180",
5 tracks 24-192"; split stack: 4 panels on 2 tracks 36-118", 6 panels on 4 tracks 36-272 3/8", 8 panels on
5 tracks 36-332"). Widths over 192" are split stack only and come with a spliced headrail (first splice no charge).
Height 20" to 108" (the wand control limit; the grids' 120" to 144" rows are not used).
Natural weaves need an edge banding color (no charge), offered as an option for those weaves only.
Left out: square-corner and premiere valances, privacy and room-darkening liners, optional splices on
headrails up to 192" ($84 each), projection brackets, wood cornices, replacement panels and headrails.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout

GROUPS = "ABCDEFGHIJKLM"
W = [48, 60, 72, 78, 84, 96, 108, 120, 132, 144, 156, 168, 180, 192, 202, 212, 222, 232, 242, 252, 262, 272, 282, 292, 302, 312, 322, 332]
H = [36, 48, 60, 72, 84, 96, 108]
MAX_W, MAX_H, MIN_W, MIN_H = 332, 108, 18, 20

# Price grids: from the first "PRICE GROUPS & OPTIONS PRICING" page to the replacement panel pages.
start = txt.index("PRICE GROUPS & OPTIONS PRICING")
prices = txt[start:txt.index("Replacement Panel Pricing", start)]
rows, group = {}, None
for line in prices.splitlines():
    m = re.search(r"GROUP ([A-Z]):", line)
    if m: group = m.group(1); continue
    m = re.match(r'\s*(\d+)\s*"\s*\(\d+(?:\.\d+)?\)\s+([\d ]+?)\s*$', line)
    if m and group:
        h, nums = int(m.group(1)), [int(x) for x in m.group(2).split()]
        if h <= MAX_H:
            assert len(nums) == len(W), (group, h, nums)
            rows.setdefault(group, []).append((h, nums))
for k in GROUPS:
    assert [r[0] for r in rows[k]] == H, (k, [r[0] for r in rows[k]])
    for h, r in rows[k]:   # prices should rise with width and height
        bad = [W[i] for i in range(1, len(r)) if r[i] < r[i - 1]]
        if bad: print(f"note: group {k} {h}\" row drops at widths {bad}")
grids = {"GSP-" + k: {"w": W, "h": H, "p": [r for _, r in rows[k]]} for k in GROUPS}

# Fabrics and colors by price group (the color pages at the end of the guide).
colors_txt = txt[txt.rindex("PRICE GROUPS & OPTIONS PRICING"):]
coll, group, colls = None, None, []
for line in colors_txt.splitlines():
    m = re.search(r"GROUP ([A-Z]):", line)
    if m: group = m.group(1)
    m = re.match(r"\s*(Roller Shade Fabric|Solar Shade Fabric|Roman Shade Fabric|Natural Shade Material): ([^,]+?)\s*[*†]*\s*$", line)
    if m:
        coll = {"kind": m.group(1), "name": m.group(2).strip(), "group": group, "colors": [], "codes": {}}
        colls.append(coll); continue
    if "Edge Banding" in line: coll = None; continue
    if coll and not re.search(r"Coordinates|^\s*[*†]", line):
        for n, code in re.findall(r"([A-Z][A-Za-zé\- ]+?)\s+(T?\d{4})\b", line):
            n = n.strip()
            coll["colors"].append(n); coll["codes"][n] = code
colls = [c for c in colls if c["colors"]]
FIX = {"BonaFide Taupe": "Bona Fide Taupe", "Softbeige": "Soft Beige"}
for c in colls:
    c["colors"] = [FIX.get(x, x) for x in c["colors"]]
    c["codes"] = {FIX.get(k, k): v for k, v in c["codes"].items()}
names = [c["name"] for c in colls]
assert len(names) == len(set(names)), names

# Swatches: match the sliding panels pictures by color number, then by collection and color name.
out_sw = os.path.join(ROOT, "src/assets/img/graber/sliding-panels")
os.makedirs(out_sw, exist_ok=True)
sw = [r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Sliding Panels"]
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower().replace("é", "e").replace("%", "")).strip("-")
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("environ", "enviro"))
missing = []
def swatch(c, color):
    code = c["codes"][color]
    code = code if code.startswith("T") else "T" + code
    r = next((x for x in sw if x["number"] == code and norm(x["collection"])[:5] == norm(c["name"])[:5]), None)
    if not r:
        r = next((x for x in sw if norm(x["collection"]).startswith(norm(c["name"])[:6]) and norm(x["name"]) == norm(color)), None)
    if not r: missing.append(c["name"] + " " + color); return None
    name = slug(c["name"]) + "-" + slug(color) + ".jpg"
    dest = os.path.join(out_sw, name)
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/sliding-panels/" + name

def label(c):
    n = re.sub(r" LF$", " light filtering", re.sub(r" BO$", " blackout", c["name"]))
    kind = {"Roller Shade Fabric": "roller fabric", "Solar Shade Fabric": "solar screen", "Roman Shade Fabric": "Roman fabric", "Natural Shade Material": "natural weave"}[c["kind"]]
    return f"{n} ({kind})"

materials = []
for c in colls:
    sws = {col: swatch(c, col) for col in c["colors"]}
    materials.append({"id": slug(c["name"]), "label": label(c), "group": "Price group " + c["group"], "grid": "GSP-" + c["group"],
                      "colors": c["colors"], "swatches": {k: v for k, v in sws.items() if v},
                      "min_w": MIN_W, "max_w": MAX_W, "min_h": MIN_H, "max_h": MAX_H})
assert len({m["id"] for m in materials}) == len(materials)
natural = [m["id"] for c, m in zip(colls, materials) if c["kind"] == "Natural Shade Material"]
fabric = [m["id"] for c, m in zip(colls, materials) if c["kind"] != "Natural Shade Material"]
assert {m["grid"] for m in materials if m["id"] in natural} == {"GSP-" + k for k in "GHIJKLM"}

# Stack direction and number of panels, with Graber's width range for each configuration (no charge).
def cfg(v, side, panels, tracks, lo, hi):
    if side == "s":
        lab, nm = f"Split (opens from the center), {panels} panels", f"Split stack, {panels} panels on {tracks} tracks"
    else:
        word = {"l": "left", "r": "right"}[side]
        lab, nm = f"Stack {word}, {panels} panels", f"Stacks {word}, {panels} panels on {tracks} tracks"
    hi_txt = {272.375: '272 3/8'}.get(hi, str(hi))
    c = {"v": v, "label": f'{lab}, {lo}" to {hi_txt}" wide', "name": nm, "add": 0, "limit": {"w": hi}}
    if lo > MIN_W: c["min_w"] = lo
    return c
single = [(2, 18, 92), (3, 18, 136), (4, 20, 180), (5, 24, 192)]
stack_choices = [cfg(f"{s}{n}", s, n, n, lo, hi) for s in "lr" for n, lo, hi in single]
stack_choices += [cfg("s4", "s", 4, 2, 36, 118), cfg("s6", "s", 6, 4, 36, 272.375), cfg("s8", "s", 8, 5, 36, 332)]

# Edge banding: required on natural weaves, no charge; not made for fabrics.
b0 = txt.index("1\" Edge Banding")
band_txt = txt[b0:txt.index("Liners: Natural Shades", b0)]
bands = [n.strip() for n, _ in re.findall(r"([A-Z][A-Za-z ]+?)\s+(7\d{3})\b", band_txt)]
assert len(bands) == 12, bands
band_choices = [{"v": "n", "label": "No edge banding", "add": 0, "quiet": True, "only": fabric}]
band_choices += [{"v": slug(b), "label": b, "name": f"{b} edge banding", "add": 0, "only": natural} for b in bands]

# Photos: only true sliding panel pictures. Do not overwrite site pictures that already exist.
photos = ["graber-1072-pleated-shades-sliding-panels-rs22-v2.jpeg", "graber-1072-pleated-shades-sliding-panels-rs22-v1.jpeg"]
kept = []
for n, f in enumerate(photos, 1):
    dest = os.path.join(ROOT, f"src/assets/img/windows/graber-sliding-panels-{n}.jpg")
    if os.path.exists(dest): print("exists, not overwritten:", dest)
    else:
        src = next(os.path.join(dp, f) for dp, _, fs in os.walk(photodir) if f in fs)
        subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", src, "--out", dest], capture_output=True, check=True)
    kept.append(f"/assets/img/windows/graber-sliding-panels-{n}.jpg")

product = {
    "slug": "graber-sliding-panels", "name": "Sliding Panels", "kind": "shade",
    "image": kept[0], "images": kept,
    "blurb": "Flat fabric or woven panels that glide on a slim track, for sliding doors, wide windows, and room dividers. Choose from roller, solar, and Roman fabrics or natural weaves. A clear wand slides the panels open to one side or from the center. Panels wider than 192 inches come with the headrail in sections that join at installation.",
    "material_label": "Fabric or weave",
    "min_w": MIN_W, "min_h": MIN_H, "max_w": MAX_W, "max_h": MAX_H,
    "depth": "at least 1 inch for a 2- or 3-track headrail, or 1¾ inches for 4 or 5 tracks. For the headrail to sit flush with the frame: 1 11/16 inches (2 tracks), 2⅛ inches (3 tracks), 2¾ inches (4 tracks), or 3½ inches (5 tracks).",
    "height_rule": "shortest",
    "materials": materials,
    "options": [
        {"key": "stack", "label": "Stack and panels", "choices": stack_choices},
        {"key": "ctrl", "label": "Control", "choices": [
            {"v": "wand", "label": "Wand control (included)", "name": "Wand control", "add": 0},
        ]},
        {"key": "band", "label": "Edge banding color", "choices": band_choices},
    ],
}

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(out, exist_ok=True)
json.dump({"product": product, "grids": grids}, open(os.path.join(out, "graber-sliding-panels.json"), "w"), indent=1, ensure_ascii=False)
for m in materials: print(m["id"], "|", m["label"], m["grid"], len(m["colors"]), "colors,", len(m["swatches"]), "swatches")
print(len(materials), "materials,", sum(len(m["colors"]) for m in materials), "colors,", sum(len(m["swatches"]) for m in materials), "swatches")
print("No swatch:", ", ".join(missing) or "none")
