"""Builds the Graber layered shades entry (scripts/graber_products/out/graber-layered-shades.json).

Reads the Graber Layered Shades US price guide (Designer list, effective November 2026) with pdftotext,
the swatch index (swatch-index.csv from graberblinds.com/free-swatches), and the swatch pictures.

Usage: python3 graber-layered-shades.py <price-list.pdf> <swatch folder> <photos folder>
Writes scripts/graber_products/out/graber-layered-shades.json ({"product": ..., "grids": ...}) and copies
swatches and photos into src/assets/img/graber/layered/ and src/assets/img/windows/.

Online scope: UltraLite cordless lift only, up to 102" wide and 96" tall, inside each fabric's cordless
size chart (page 11 of the guide). Graber's standard lift is continuous loop, and cordless is a surcharge;
since cordless is the only lift sold online, its surcharge is added into every grid price, so the grids
read "shade plus cordless lift". Heathered is not made with the cordless lift, so it is left out.
Motors, continuous loop, and bay or corner sets stay with the in-home consultation.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
txt = txt[txt.index("Designer US List"):]   # the price pages, at the back
assert "Effective November 2026" in txt[:200]

# UltraLite cordless lift surcharge, from the options pricing table.
CORDLESS = int(re.search(r"UltraLite Cordless Lift\s+(\d+)", txt).group(1))
assert CORDLESS == 137, CORDLESS

# Price grids, groups A to F. Widths to 102"; heights to 96" (the tallest cordless shade).
W = [24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 96, 102]
grids, group, fabrics_of = {}, None, {}
prices = txt[:txt.index("Options Pricing")]
for line in prices.splitlines():
    m = re.search(r"PRICE GROUP ([A-F]):\s+(.*)$", line)
    if m:
        group = m.group(1)
        fabrics_of[group] = [f.strip() for f in m.group(2).split(",")]
        grids["GLY-" + group] = {"w": W, "h": [], "p": []}
        continue
    m = re.match(r'\s+(\d+)" \([\d.]+\)\s+([\d ]+)$', line)
    if group and m:
        H, nums = int(m.group(1)), [int(x) for x in m.group(2).split()]
        assert len(nums) == 13, line
        if H > 96: continue
        g = grids["GLY-" + group]; g["h"].append(H); g["p"].append([n + CORDLESS for n in nums])
assert len(grids) == 6 and all(g["h"] == [36, 42, 48, 54, 60, 66, 72, 78, 84, 96] for g in grids.values()), {k: g["h"] for k, g in grids.items()}

# Colors by fabric, from the price guide's color pages.
colors_txt = txt[txt.index("COLORS"):]
names = [f for fs in fabrics_of.values() for f in fs]
colors, cur = {}, None
for line in colors_txt.splitlines():
    s = line.strip()
    if "PRICE GROUP" in s or not s: continue
    if s in names: cur = s; colors[cur] = []; continue
    if cur:
        for name, num in re.findall(r"([A-Z][A-Za-zè&' ]+?)\s+(\d{4})\b", s):
            name = name.strip().replace("Artic Fox", "Arctic Fox")   # spelling in the guide
            colors[cur].append((name, num))
assert set(colors) == set(names), set(names) ^ set(colors)

# Largest cordless shade by fabric: Graber's cordless size chart (page 11). For each "width up to"
# column, the tallest "length up to" row that is shaded. A fabric not listed uses the main chart.
CHART_W = [24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90, 96, 102]
CHART = {
    "main":          [66, 78, 90, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96],
    "Oceanfront":    [66, 78, 90, 96, 96, 96, 96, 96, 96, 96, 96, 90, 78, 72],
    "Beachside":     [96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 72, 42, 0, 0],
    "Coastal Ridge": [66, 78, 90, 96, 96, 96, 96, 96, 96, 96, 96, 90, 78, 72],
    "Cordillera":    [66, 78, 90, 96, 96, 96, 96, 96, 96, 84, 84, 84, 84, 72],
    "Herard":        [66, 78, 90, 96, 96, 96, 96, 90, 78, 78, 72, 72, 72, 72],
    "Linen Dream":   [69] * 14,
    "Papyrus":       [66, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74],
    "Vanoise":       [66, 78, 90, 96, 96, 96, 96, 96, 84, 84, 84, 84, 78, 72],
}
# Shaded light gray on the chart (large cassette, more depth to sit flush): Beachside over 78" tall,
# Coastal Ridge over 66" tall, Papyrus over 24" tall. The depth note covers them.

def caps(fabric):
    row = CHART.get(fabric, CHART["main"])
    out = []
    for w, h in zip(CHART_W, row):
        if not h: break
        if out and out[-1][1] == h: out[-1][0] = w
        else: out.append([w, h])
    return out

LEVEL = {"Glorieta": "Sheer", "Glorieta Sheen": "Sheer", "Papyrus": "Sheer", "Spascape": "Sheer",
         "Linen Dream": "Room Darkening", "Heathered": "Room Darkening"}

# Swatch pictures: match on collection and color name, then on the color number within the collection.
sw = [r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Layered Shades"]
def find_swatch(fabric, name, num):
    for r in sw:
        if r["collection"] == fabric and r["name"].lower() == name.lower(): return r
    for r in sw:
        if r["collection"] == fabric and r["number"] == num: return r
    return None

out_sw = os.path.join(ROOT, "src/assets/img/graber/layered")
os.makedirs(out_sw, exist_ok=True)
materials, missing, cap_sets = [], [], {}
for group in "ABCDEF":
    for fabric in fabrics_of[group]:
        if fabric == "Heathered": continue   # not made with the UltraLite cordless lift
        cols, swatches = [], {}
        for name, num in colors[fabric]:
            cols.append(name)
            r = find_swatch(fabric, name, num)
            if not r: missing.append(f"{fabric} {name} {num}"); continue
            slug = re.sub(r"[^a-z0-9]+", "-", f"{fabric}-{name}".lower().replace("è", "e")).strip("-") + ".jpg"
            dest = os.path.join(out_sw, slug)
            if not os.path.exists(dest):
                subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
            swatches[name] = "/assets/img/graber/layered/" + slug
        c = caps(fabric)
        mid = "L" + re.sub(r"[^A-Za-z]", "", fabric)[:12]
        cap_sets.setdefault(json.dumps(c), []).append(mid)
        materials.append({
            "id": mid, "label": fabric, "group": LEVEL.get(fabric, "Light Filtering"), "grid": "GLY-" + group,
            "colors": cols, "swatches": swatches,
            "max_w": c[-1][0], "max_h": max(h for _, h in c),
        })
order = ["Sheer", "Light Filtering", "Room Darkening"]
materials.sort(key=lambda m: (order.index(m["group"]), m["grid"], m["label"]))

# The lift: one cordless choice per size chart, each for the fabrics that share it. Only one shows for
# any fabric, so the page does not show a lift menu.
lift = [{"v": "cl" + (str(k) if k else ""), "label": "UltraLite cordless lift (included)", "name": "cordless lift", "add": 0,
         "quiet": True, "caps": json.loads(c), "only": ids} for k, (c, ids) in enumerate(cap_sets.items())]

HEM = ["Black Satin", "Classic Gray", "Coffee", "Cream", "Sand", "White Satin"]
product = {
    "slug": "graber-layered-shades", "name": "Layered Shades", "kind": "shade",
    "image": "/assets/img/windows/graber-layered-shades-1.jpg",
    "images": [f"/assets/img/windows/graber-layered-shades-{k}.jpg" for k in range(1, 5)],
    "blurb": "Two layers of fabric with alternating sheer and solid stripes. Line the stripes up for a soft view outside, or offset them for privacy. Made to your measurements with a cordless lift and a fabric-wrapped cassette.",
    "material_label": "Fabric", "min_w": 12, "min_h": 12, "max_w": 102, "max_h": 96,
    "depth": "at least 1¾ inches to partly recess the cassette, or about 4¼ inches for it to sit flush with the frame (5½ inches for the largest Beachside and Coastal Ridge shades and most Papyrus shades, which come with the large cassette).",
    "height_rule": "longest",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": lift},
        {"key": "cassette", "label": "Cassette", "choices": [
            {"v": "round", "label": "Round cassette (included)", "add": 0, "quiet": True},
            {"v": "square", "label": "Square cassette", "name": "square cassette", "add": 0},
        ]},
        {"key": "hem", "label": "Bottom bar color", "choices": [
            {"v": "match", "label": "Matched to the fabric (included)", "add": 0, "quiet": True},
            *[{"v": re.sub(r"[^a-z]", "", h.lower()), "label": h, "name": h + " bottom bar", "add": 0} for h in HEM],
        ]},
    ],
}

# Photos: room scenes and a close-up from graberblinds.com, resized for the web.
picks = ["Graber-4227-layered-shade-rs25-v1.jpg", "graber-4248-layered-shades-rs22-V2.jpeg",
         "layered-cordless-small-vane-po21-v1.jpeg", "graber-4143-layered-shades-rs20-v3.jpeg"]
for k, f in enumerate(picks, 1):
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f),
                    "--out", os.path.join(ROOT, f"src/assets/img/windows/graber-layered-shades-{k}.jpg")], capture_output=True, check=True)

os.makedirs(os.path.join(ROOT, "scripts/graber_products/out"), exist_ok=True)
json.dump({"source": "Graber Designer US list prices, Layered Shades, effective November 2026", "product": product, "grids": grids},
          open(os.path.join(ROOT, "scripts/graber_products/out/graber-layered-shades.json"), "w"), indent=1, ensure_ascii=False)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors,", len(missing), "without a swatch picture")
for x in missing: print("  no swatch:", x)
for m in materials: print(" ", m["group"], "|", m["label"], "|", m["grid"], "|", len(m["colors"]), "|", m["max_w"], "x", m["max_h"])
for c in lift: print("  lift", c["v"], c["caps"], c["only"])
