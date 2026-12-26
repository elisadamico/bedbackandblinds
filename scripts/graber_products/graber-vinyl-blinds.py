"""Builds the Graber vinyl blinds entry. Writes scripts/graber_products/out/graber-vinyl-blinds.json
({"product": ..., "grids": ...}) for merging into src/_data/graber.json.

Source: Graber Horizontal Vinyl Blinds US Price Guide, "Designer US List — Effective November 2026"
(graber-designer-horizontal-vinyl-blinds-price-list-us (3).pdf).
Swatches: swatch-index.csv and swatch pictures from graberblinds.com/free-swatches. The horizontal vinyl collections
coordinate with Graber's vinyl vertical blinds, so a color missing under "Vinyl Blinds" falls back to the vertical
blind swatch of the same collection and color.

Usage: python3 graber-vinyl-blinds.py <vinyl price list.pdf> <swatch folder> <photos folder>

Online scope: 2" cordless lift with wand tilt (the only lift this list prices), one blind per headrail.
17½" (inside mount; 17" outside) to 84" wide, 24" to 78" tall. The 17" outside-mount minimum is not offered because
the pricing engine cannot set limits by mount.
Valance: 2" single-slat valance included, or the double valance at the price-chart surcharge.
Left out: tilt only, multiple blinds on one headrail, cut-outs, ring tilt and sky poles, projection brackets, wood cornices.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
pdf, swdir, photodir = sys.argv[1:4]
SLUG = "graber-vinyl-blinds"
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
assert "Designer US List — Effective November 2026" in txt

# ---- Price grids (groups A, B, C) and double valance surcharges, trimmed to 84" W x 78" H.
W = [18, 24, 31, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90, 96, 108, 120]
MAX_W, MAX_H = 84, 78
prices = txt[txt.index("PRICE GROUPS &"):txt.index("Replacement Valance Pricing")]
rows, dv, group = {}, {}, None
for line in prices.splitlines():
    m = re.search(r"PRICE GROUP ([ABC]):", line)
    if m: group = m.group(1); continue
    m = re.match(r"\s+(\d+) \([\d.]+\)\s+([\d ]+)$", line)
    if group and m:
        nums = [int(x) for x in m.group(2).split()]
        assert len(nums) == len(W), line
        rows.setdefault(group, []).append((int(m.group(1)), nums))
    m = re.match(r"\s+Double Valance\s+([\d ]+)$", line)
    if group and m:
        dv[group] = [int(x) for x in m.group(1).split()]
        assert len(dv[group]) == len(W)
wi = [i for i, w in enumerate(W) if w <= MAX_W]
grids = {}
for k in "ABC":
    assert len(rows[k]) == 12, (k, len(rows[k]))
    keep = [r for r in rows[k] if r[0] <= MAX_H]
    grids["GVY-" + k] = {"w": [W[i] for i in wi], "h": [r[0] for r in keep], "p": [[r[1][i] for i in wi] for r in keep]}
    assert grids["GVY-" + k]["h"][-1] == MAX_H

# ---- Collections and colors (the color pages).
GROUP_OF = {"Crown": "A", "Cachet": "B", "Fiber": "B", "Linen": "B", "Quantum": "B", "Rapture": "B",
            "Coronation": "C", "Georgetown": "C", "Homespun II": "C", "Kensington": "C", "Safari": "C"}
ctext = txt[txt.rindex("COLORS"):]
lines = ctext.splitlines()
colors, cur = {}, None
for line in lines:
    s = line.strip()
    if s in GROUP_OF: cur = s; colors[cur] = []; continue
    if not cur or "PRICE GROUP" in s or "Cordless Horizontal" in s or "Homespun II, Kensington" in s: continue
    for name, num in re.findall(r"([A-Z][\w' ]+?)\s+(3\d{3})\b", line):
        colors[cur].append((name.strip().replace("Captol Hill", "Capitol Hill"), num))
assert set(colors) == set(GROUP_OF), set(GROUP_OF) - set(colors)
assert sum(len(v) for v in colors.values()) == 60, {k: len(v) for k, v in colors.items()}

# ---- Swatches.
out_sw = os.path.join(ROOT, "src/assets/img/graber/vinyl")
os.makedirs(out_sw, exist_ok=True)
idx = list(csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))))
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
missing, fallback = [], []
def swatch(coll, name):
    r = next((x for x in idx if x["line"] == "Vinyl Blinds" and x["collection"] == coll and x["name"] == name), None)
    if not r:
        r = next((x for x in idx if x["line"] == "Vertical Blinds" and x["collection"] == coll and x["name"] == name), None)
        if r: fallback.append(f"{coll} {name}")
    if not r: missing.append(f"{coll} {name}"); return None
    f = slug(coll) + "-" + slug(name) + ".jpg"
    dest = os.path.join(out_sw, f)
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]),
                        "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/vinyl/" + f

materials = []
for coll, k in GROUP_OF.items():
    names = sorted(n for n, _ in colors[coll])
    sws = {n: swatch(coll, n) for n in names}
    materials.append({"id": slug(coll).replace("-", ""), "label": coll, "group": "Price group " + k, "grid": "GVY-" + k,
                      "colors": names, "swatches": {n: s for n, s in sws.items() if s},
                      "min_w": 17.5, "max_w": MAX_W, "min_h": 24, "max_h": MAX_H})
ids = lambda k: [m["id"] for m in materials if m["grid"] == "GVY-" + k]
dv_rules = lambda k: [[W[i], MAX_H, dv[k][i]] for i in wi]
product = {
    "slug": SLUG, "name": "Vinyl Blinds", "kind": "blind",
    "image": f"/assets/img/windows/{SLUG}-1.jpg",
    "images": [f"/assets/img/windows/{SLUG}-{n}.jpg" for n in range(1, 4)],
    "blurb": "Sturdy 2 inch vinyl slats that darken a room and wipe clean, a good value for kitchens, baths, and bedrooms. Made to your measurements, cordless with a wand tilt, and finished with a valance.",
    "material_label": "Collection", "min_w": 17.5, "min_h": 24, "max_w": MAX_W, "max_h": MAX_H,
    "depth": "at least ¾ inch to partly recess the headrail, or about 3⁵⁄₁₆ inches (4 inches with the double valance) for it to sit flush with the frame.",
    "height_rule": "longest",
    "materials": materials,
    "options": [{"key": "valance", "label": "Valance", "choices": [
        {"v": "std", "label": '2" single-slat valance (included)', "name": "Single-slat valance", "add": 0},
        *[{"v": "dbl" + k.lower(), "label": '3" double valance', "name": "Double valance", "add": {"rules": dv_rules(k)}, "only": ids(k)} for k in "ABC"],
    ]}],
}

for n, f in enumerate(["graber-3125-horizontal-vinyl-blinds-ed18-v6.jpeg", "horizontal-2-inch-vinyl-cordless-po23-v2.jpeg",
                       "horizontal-2-inch-vinyl-cordless-po23-v3.jpeg"], 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/{SLUG}-{n}.jpg")], capture_output=True, check=True)

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
json.dump({"product": product, "grids": grids}, open(os.path.join(HERE, "out", SLUG + ".json"), "w"), indent=1, ensure_ascii=False)
for m in materials: print(m["id"], m["label"], m["grid"], len(m["colors"]), "colors,", len(m["swatches"]), "swatches:", ", ".join(m["colors"]))
print("Swatch from vertical blinds:", fallback)
print("No swatch:", missing or "none")
