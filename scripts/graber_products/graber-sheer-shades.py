"""Builds the Graber sheer shades entry (scripts/graber_products/out/graber-sheer-shades.json).

Reads the Graber Sheer Shades US price guide (Designer list, effective November 2026, price pages
updated 11/4/2026) with pdftotext, the swatch index (swatch-index.csv from graberblinds.com/free-swatches),
and the swatch pictures.

Usage: python3 graber-sheer-shades.py <price-list.pdf> <swatch folder> <photos folder>
Writes scripts/graber_products/out/graber-sheer-shades.json ({"product": ..., "grids": ...}) and copies
swatches into src/assets/img/graber/sheer/ and photos into src/assets/img/windows/ (only photo files that
do not exist yet; graber-sheer-shades-1 was already there).

Online scope: cordless lift only, up to 102" wide and 110" tall, inside each fabric's cordless size chart
(pages 14 and 15 of the guide, read by eye from the shaded charts). Graber's standard lift is continuous
loop at no charge, and cordless is a $137 surcharge; since cordless is the only lift sold online, the
surcharge is added into every grid price, so the grids read "shade plus cordless lift".
Two fabrics have separate charts for some colors: Glessner 3" (Limestone 6111 and Rodeo Drive 6118 are
narrower when tall) and Modern Grid 1" (Executive Gray 5301, Lilac 5302, Ocean Breeze 5303 narrower when
tall). The stricter chart is used for every color of those two fabrics.
Free choices: round or square cassette, and bottom rail color (matched by default, or one of five).
Left out: continuous loop, motors, bay and corner sets, projection brackets.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
full = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
txt = full[full.index("OPTIONS PRICING"):]
assert "Designer US List — Effective November 2026" in txt[:400]

opts = txt[txt.index("Options Pricing"):txt.index("COLORS")]
CORDLESS = int(re.search(r"Cordless Lift\s+(\d+)", opts).group(1))
assert CORDLESS == 137, CORDLESS
assert re.search(r"Bottomrail Color\s+No charge", opts) and re.search(r"Square or Round Cassettes, Standard\s+.\s+No charge", opts)

# Price grids, groups A to E: widths to 102", heights to 110" (all of the chart).
grids, group = {}, None
for line in txt[:txt.index("Options Pricing")].splitlines():
    m = re.search(r"PRICE GROUP ([A-E]):", line)
    if m: group = m.group(1); continue
    m = re.match(r"\s+Height up to\s+([\d ]+)$", line)
    if group and m:
        grids["GSH-" + group] = {"w": [int(x) for x in m.group(1).split()], "h": [], "p": []}; continue
    m = re.match(r"\s+(\d+) \([\d.]+\)\s+([\d ]+)$", line)
    if group and m:
        H, nums = int(m.group(1)), [int(x) for x in m.group(2).split()]
        g = grids["GSH-" + group]
        assert len(nums) == len(g["w"]), line
        g["h"].append(H); g["p"].append([x + CORDLESS for x in nums])
assert sorted(grids) == ["GSH-" + k for k in "ABCDE"]
assert all(g["w"] == [24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 96, 102] and g["h"] == [36, 42, 48, 54, 60, 66, 72, 78, 84, 96, 110] for g in grids.values())

# Colors by fabric, from the color pages. A few colors listed under one fabric are its other vane size
# (e.g. "Silversmith 2"" under Lustrous 1"); they are moved by color number.
MOVE = {"5225": 'Lustrous 2"', "5244": 'Surfside 3"', "5255": 'Deco Diamond 3"', "5310": 'Starlight 3"'}
colors, grp, cur = {}, None, None
for line in txt[txt.index("COLORS"):].splitlines():
    m = re.search(r"PRICE GROUP ([A-E]):", line)
    if m: grp = m.group(1); continue
    s = line.strip()
    if not grp or not s: continue
    m =re.fullmatch(r"([A-Z][A-Za-z ]+?) (\d(?: \d/\d)?)\"", s)
    if m:
        cur = (m.group(1), m.group(2)); colors[cur] = {"group": grp, "colors": []}; continue
    found = re.findall(r"([A-Z][A-Za-z ]+?)(?: \d\")?\s+(\d{4})\b", s)
    if cur and found:
        for name, num in found:
            key = cur
            if num in MOVE:
                f, size = MOVE[num].rsplit(" ", 1)
                key = (f, size.rstrip('"'))
                colors.setdefault(key, {"group": grp, "colors": []})
            colors[key]["colors"].append(name.strip())
# Size label for the vane: 2 3/4 -> 2¾.
size_label = lambda s: s.replace(" 3/4", "¾")
EXPECT = {"A": 4, "B": 9, "C": 5, "D": 3, "E": 5}
for g, n in EXPECT.items():
    assert sum(1 for v in colors.values() if v["group"] == g) == n, (g, [k for k, v in colors.items() if v["group"] == g])

# Cordless size charts: [[width up to, tallest length], ...], first that fits the width.
FULL = [[102, 110]]
NARROW_WIDE = [[84, 110], [90, 60], [96, 54], [102, 48]]
CHART = {
    "Alpine 2": [[72, 110], [78, 102], [84, 66], [90, 60], [96, 54], [102, 48]],
    "Roslin 1": [[72, 110], [78, 102], [84, 66], [90, 60], [96, 54], [102, 48]],
    "Modern Grid 1": [[72, 110], [78, 102], [84, 60], [90, 60], [96, 54], [102, 48]],   # 5301-5303; stricter, used for all
    "Marisco 2": [[96, 110], [102, 96]], "Marisco 2 3/4": [[96, 110], [102, 96]],
    "Evening Star 2": NARROW_WIDE, "Starlight 3": NARROW_WIDE, "Surfside 3": NARROW_WIDE,
    "Deco Diamond 3": NARROW_WIDE, "San Simeon 3": NARROW_WIDE,
    "Glessner 3": NARROW_WIDE,   # 6111, 6118 (and 6109); stricter, used for all
}
assert set(CHART) <= {f"{f} {z}" for f, z in colors}, set(CHART) - {f"{f} {z}" for f, z in colors}
ROOM_DARKENING = {"Evening Star", "San Simeon"}

# Swatches, matched on fabric and color name (the same color in another vane size shares a swatch).
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
sw = {(norm(r["collection"]), norm(r["name"])): r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Sheer Shades"}
out_sw = os.path.join(ROOT, "src/assets/img/graber/sheer")
os.makedirs(out_sw, exist_ok=True)
missing = []
def swatch(fabric, color):
    r = sw.get((norm(fabric), norm(color)))
    if not r: missing.append(f"{fabric} {color}"); return None
    name = slug(f"{fabric}-{color}") + ".jpg"
    dest = os.path.join(out_sw, name)
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/sheer/" + name

materials, cap_sets = [], {}
for (fabric, size), v in sorted(colors.items(), key=lambda kv: (kv[1]["group"], kv[0])):
    key = f"{fabric} {size}"
    caps = CHART.get(key, FULL)
    mid = "S" + re.sub(r"[^A-Za-z]", "", fabric)[:15] + size.replace(" 3/4", "34")
    cap_sets.setdefault(json.dumps(caps), []).append(mid)
    cols = sorted(v["colors"])
    materials.append({
        "id": mid, "label": f'{fabric} {size_label(size)}"', "group": "Room Darkening" if fabric in ROOM_DARKENING else "Light Filtering",
        "grid": "GSH-" + v["group"], "colors": cols, "swatches": {c: u for c in cols if (u := swatch(fabric, c))},
        "min_w": 12, "max_w": caps[-1][0], "min_h": 12, "max_h": max(h for _, h in caps),
    })
assert len({m["id"] for m in materials}) == len(materials)
order = ["Light Filtering", "Room Darkening"]
materials.sort(key=lambda m: (order.index(m["group"]), m["grid"], m["label"]))

# The lift: one cordless choice per size chart, each for the fabrics that share it. Only one shows for
# any fabric, so the page does not show a lift menu.
lift = [{"v": "cl" + (str(k) if k else ""), "label": "Cordless lift (included)", "name": "cordless lift", "add": 0,
         "quiet": True, "caps": json.loads(c), "only": ids} for k, (c, ids) in enumerate(cap_sets.items())]

RAIL = ["Classic Gray", "Coffee", "Cream", "Sand", "White Satin"]
product = {
    "slug": "graber-sheer-shades", "name": "Sheer Shades", "kind": "shade",
    "image": "/assets/img/windows/graber-sheer-shades-1.jpg",
    "images": [f"/assets/img/windows/graber-sheer-shades-{k}.jpg" for k in range(1, 5)],
    "blurb": "Soft fabric vanes float between two sheer layers. Tilt the vanes open for a soft view outside, or close them for privacy. Made to your measurements with a cordless lift and a fabric-wrapped cassette.",
    "material_label": "Fabric", "min_w": 12, "min_h": 12, "max_w": 102, "max_h": 110,
    "depth": "at least 1¾ inches to partly recess the cassette, or about 4¼ inches for it to sit flush with the frame (5½ inches for some of the tallest shades, which come with the large cassette).",
    "height_rule": "longest",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": lift},
        {"key": "cassette", "label": "Cassette", "choices": [
            {"v": "round", "label": "Round cassette (included)", "add": 0, "quiet": True},
            {"v": "square", "label": "Square cassette", "name": "square cassette", "add": 0},
        ]},
        {"key": "rail", "label": "Bottom rail color", "choices": [
            {"v": "match", "label": "Matched to the fabric (included)", "add": 0, "quiet": True},
            *[{"v": re.sub(r"[^a-z]", "", r.lower()), "label": r, "name": r + " bottom rail", "add": 0} for r in RAIL],
        ]},
    ],
}

# Photos: room scenes and a cordless close-up from graberblinds.com, resized for the web. Number 1
# already exists (San Simeon living room), so only files that are missing are written.
picks = {2: "graber-6181-sheer-shades-cu19-v4.jpeg", 3: "sheer-shades-cordless-po23-v7.jpeg", 4: "graber-5250-sheer-shades-rs20-v3.jpeg"}
for k, f in picks.items():
    dest = os.path.join(ROOT, f"src/assets/img/windows/graber-sheer-shades-{k}.jpg")
    if os.path.exists(dest): print("  photo exists, left alone:", dest); continue
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f), "--out", dest], capture_output=True, check=True)

out = os.path.join(ROOT, "scripts/graber_products/out")
os.makedirs(out, exist_ok=True)
json.dump({"source": "Graber Designer US list prices, Sheer Shades, effective November 2026", "product": product, "grids": grids},
          open(os.path.join(out, "graber-sheer-shades.json"), "w"), indent=1, ensure_ascii=False)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors,", len(missing), "without a swatch picture")
for x in missing: print("  no swatch:", x)
for m in materials: print(" ", m["id"], "|", m["group"], "|", m["label"], "|", m["grid"], "|", m["max_w"], "x", m["max_h"], "|", ", ".join(m["colors"]))
for c in lift: print("  lift", c["v"], c["caps"], c["only"])
