"""Builds the Graber pleated shades entry (scripts/graber_products/out/graber-pleated-shades.json).

Reads the Graber Pleated Shades US price guide (Designer list, effective November 2026, price pages
updated 11/4/2026) with pdftotext, the swatch index (swatch-index.csv from graberblinds.com/free-swatches),
and the swatch pictures.

Usage: python3 graber-pleated-shades.py <price-list.pdf> <swatch folder> <photos folder>
Writes scripts/graber_products/out/graber-pleated-shades.json ({"product": ..., "grids": ...}) and copies
swatches into src/assets/img/graber/pleated/ and photos into src/assets/img/windows/ (only photo files
that do not exist yet; graber-pleated-shades-1 and -2 were already there).

Online scope: cordless lift only (a $137 surcharge; every lift costs extra, and cordless is the only one
offered here). The surcharge is added into every grid price, so the grids read "shade plus cordless lift"
and the "From" price is right. Cordless bottom up/top down is a +$110 choice (Graber prices it as an
addition to a cordless shade). Single panels only (no overlaps), so the widest shade is the fabric width
(84" for 1" FashionPleat Desert, the outlined area on its price chart), and at most 86" tall.
Graber's cordless area limits (page 6) go on each fabric as max_sqft.
Privacy liner is a choice on the fabrics that take one (blackout liner is not made with the cordless lift).
Left out: continuous loop, motors, sun up/sun down, Perfect-Vue, side channels, sky poles, multiple shades
on one headrail, overlaps, arches, angled tops, skylights, liner-only shades, and rail color choices
(rails come color matched to the fabric).
"""
import csv, json, math, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
full = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
txt = full[full.index("PRICE GROUPS & OPTIONS PRICING"):]
assert "Designer US List — Effective November 2026" in txt[:400]

# Options pricing.
opts = txt[txt.index("Options Pricing"):txt.index("COLORS")]
CORDLESS = int(re.search(r"\n\s*Cordless Lift\s+(\d+)", opts).group(1))
TDBU = int(re.search(r"Bottom Up/Top\s+(\d+)\s+add to price of a cordless lift shade", opts).group(1))
assert (CORDLESS, TDBU) == (137, 110), (CORDLESS, TDBU)

# Price grids, groups A to I, with the privacy liner charge by width. Widths to 96" (the widest
# single-panel fabric is 94"); heights to 90" (the row that covers the 86" cordless limit).
grids, liner, group, widths = {}, {}, None, None
for line in txt[:txt.index("Options Pricing")].splitlines():
    m = re.search(r"PRICE GROUP ([A-I]):", line)
    if m: group = m.group(1); widths = None; continue
    m = re.match(r'\s+Height up to\s+((?:\d+"\s*)+)$', line)
    if group and m: widths = [int(x) for x in re.findall(r"(\d+)\"", m.group(1))]; continue
    m = re.match(r'\s+(\d+)" \([\d.]+\)\s+([\d ]+)$', line)
    if group and widths and m:
        H, nums = int(m.group(1)), [int(x) for x in m.group(2).split()]
        if H > 90: continue
        assert len(nums) == len(widths), line
        n = widths.index(96) + 1
        g = grids.setdefault("GPL-" + group, {"w": widths[:n], "h": [], "p": []})
        g["h"].append(H); g["p"].append([x + CORDLESS for x in nums[:n]])
        continue
    m = re.match(r"\s+Privacy Liner\s+([\d ]+)$", line)
    if group and widths and m:
        nums = [int(x) for x in m.group(1).split()]
        liner[group] = nums[:widths.index(96) + 1]
assert sorted(grids) == ["GPL-" + k for k in "ABCDEFGHI"], sorted(grids)
assert all(g["h"] == [36, 42, 48, 54, 60, 66, 72, 78, 84, 90] and g["w"][-1] == 96 for g in grids.values())
assert len({tuple(v) for v in liner.values()}) == 1 and len(liner) == 9, liner   # same in every group
LINER = list(liner.values())[0]
LINER_W = grids["GPL-A"]["w"]

# Fabrics by price group and pleat: (fabric, pleat, fabric width, privacy, liner available, min height).
# From Fabric Styles and Information (page 3) and the cordless size chart (page 6).
FP, EP, E2 = '1" FashionPleat', '1" EvenPleat', '2" EvenPleat'
WIDTH = {"Aberdeen": 92, "Allure": 72, "Canyon Ridge": 92, "Cloud Metal": 94, "Debonair": 94, "Desert": 94,
         "Grasscloth": 72, "Inkblot": 92, "Marina": 94, "Prescott": 94, "Sahara Ridge": 94, "Serendipity": 92,
         "Sheer Linen": 72, "Spring Bloom": 92, "Terrain": 94}
SHEER = {"Serendipity", "Sheer Linen"}                 # rated Sheer; the rest are Light Filtering
NO_LINER = {"Serendipity", "Sheer Linen"}              # no liner available
GROUPS = {
    "A": [("Allure", FP), ("Sheer Linen", FP)],
    "B": [("Desert", FP)],
    "C": [("Allure", EP), ("Sheer Linen", EP)],        # liner-only shades left out
    "D": [("Desert", EP), ("Serendipity", EP)],
    "E": [("Debonair", EP), ("Sahara Ridge", EP), ("Terrain", EP)],
    "F": [("Aberdeen", EP), ("Inkblot", EP), ("Spring Bloom", EP)],
    "G": [(f, E2) for f in ["Cloud Metal", "Debonair", "Desert", "Grasscloth", "Marina", "Prescott", "Sahara Ridge", "Terrain"]],
    "H": [("Canyon Ridge", E2), ("Serendipity", E2), ("Sheer Linen", E2)],   # liner-only shades left out
    "I": [("Aberdeen", E2)],
}
# Cordless lift maximum area (page 6), square inches.
AREA = {("Debonair", EP): 5400, **{(f, p): 6400 for f in ["Aberdeen", "Desert", "Sahara Ridge", "Terrain"] for p in (FP, EP)},
        ("Serendipity", EP): 7000, ("Prescott", E2): 4000,
        **{(f, E2): 4800 for f in ["Aberdeen", "Cloud Metal", "Debonair", "Marina", "Sahara Ridge", "Terrain"]},
        **{(f, E2): 6000 for f in ["Canyon Ridge", "Desert", "Serendipity"]}, ("Sheer Linen", E2): 7400}
MIN_H = {FP: 9, EP: 9, E2: 12}   # 1" EvenPleat goes to 6" with the standard lift, 9" with bottom up/top down
MAX_H = 86
TDBU_MAX_W = 84                  # bottom up/top down: 15" to 84" wide (72" fabrics stop at 72")

# Colors by price group and fabric, from the color pages.
FIX = {"Botantical Garden": "Botanical Garden", "Navy Moasic": "Navy Mosaic"}   # spelling in the guide
colors, grp, cur = {}, None, None
for line in txt[txt.index("COLORS"):].splitlines():
    m = re.search(r"PRICE GROUP ([A-I]):", line, re.I)
    if m: grp = m.group(1).upper(); cur = None; continue
    s = line.strip()
    if not grp or not s or s.startswith(("NOTE", "Updated")): continue
    names = [f for f, _ in GROUPS[grp]] + ["Liner only Shades"]
    if s in names: cur = s; colors[(grp, cur)] = []; continue
    found = re.findall(r"([A-Z][A-Za-z' -]+?)\s+(\d{4})\b", s)
    if cur and found: colors[(grp, cur)] += [FIX.get(n.strip(), n.strip()) for n, _ in found]
for g, fs in GROUPS.items():
    for f, _ in fs: assert colors.get((g, f)), (g, f)

# Swatch pictures, matched on fabric and color name (the same color in 1" and 2" pleats shares a swatch).
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
sw = {(norm(r["collection"]), norm(r["name"])): r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] == "Pleated Shades"}
out_sw = os.path.join(ROOT, "src/assets/img/graber/pleated")
os.makedirs(out_sw, exist_ok=True)
missing = []
def swatch(fabric, color):
    r = sw.get((norm(fabric), norm(color)))
    if not r: missing.append(f"{fabric} {color}"); return None
    name = slug(f"{fabric}-{color}") + ".jpg"
    dest = os.path.join(out_sw, name)
    if not os.path.exists(dest):
        subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75", os.path.join(swdir, r["image"]), "--out", dest], capture_output=True, check=True)
    return "/assets/img/graber/pleated/" + name

PCODE = {FP: "F", EP: "E", E2: "2"}
materials = []
for grp, fs in GROUPS.items():
    for fabric, pleat in fs:
        cols = colors[(grp, fabric)]
        max_w = 84 if (fabric, pleat) == ("Desert", FP) else WIDTH[fabric]
        m = {"id": "P" + PCODE[pleat] + re.sub(r"[^A-Za-z]", "", fabric)[:10], "label": f"{fabric}, {pleat}",
             "group": "Sheer" if fabric in SHEER else "Light Filtering", "grid": "GPL-" + grp,
             "colors": sorted(cols), "swatches": {c: u for c in sorted(cols) if (u := swatch(fabric, c))},
             "min_w": 12, "max_w": max_w, "min_h": MIN_H[pleat], "max_h": MAX_H}
        if (fabric, pleat) in AREA: m["max_sqft"] = math.ceil(AREA[(fabric, pleat)] / 144 * 1e4) / 1e4   # rounded up past the 4th place: exact for sizes in eighths
        materials.append(m)
assert len({m["id"] for m in materials}) == len(materials)
order = ["Sheer", "Light Filtering"]
materials.sort(key=lambda m: (order.index(m["group"]), m["grid"], m["label"]))
liner_ids = [m["id"] for m in materials if m["label"].split(",")[0] not in NO_LINER]

product = {
    "slug": "graber-pleated-shades", "name": "Pleated Shades", "kind": "shade",
    "image": "/assets/img/windows/graber-pleated-shades-1.jpg",
    "images": [f"/assets/img/windows/graber-pleated-shades-{k}.jpg" for k in range(1, 5)],
    "blurb": "Crisp, even pleats in prints, textures, and solid colors. Made to your measurements with a cordless lift. Choose 1-inch or 2-inch pleats, and add a privacy liner for more privacy. EvenPleat styles have a back support that keeps the pleats evenly spaced.",
    "material_label": "Fabric", "min_w": 12, "min_h": 9, "max_w": 94, "max_h": MAX_H,
    "depth": "at least ⅝ inch to partly recess the headrail, or about 2⅜ inches (2⅝ inches for 2-inch pleats) for it to sit flush with the frame.",
    "height_rule": "longest",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": [
            {"v": "cl", "label": "Cordless lift (included)", "name": "cordless lift", "add": 0, "quiet": True},
            {"v": "td", "label": "Cordless top-down/bottom-up", "name": "top-down/bottom-up", "add": TDBU,
             "min_w": 15, "limit": {"w": TDBU_MAX_W}},
        ]},
        {"key": "liner", "label": "Liner", "choices": [
            {"v": "n", "label": "No liner (included)", "add": 0, "quiet": True},
            {"v": "p", "label": "Privacy liner", "name": "privacy liner", "add": {"rules": [[w, MAX_H, p] for w, p in zip(LINER_W, LINER)]},
             "only": liner_ids},
        ]},
    ],
}

# Photos: room scenes from graberblinds.com, resized for the web. Numbers 1 and 2 already exist
# (Inkblot living room and 2" Desert office), so only files that are missing are written.
picks = {3: "graber-0681-pleated-shades-rs22-v3.jpeg", 4: "graber-2409-pleated-shades-bo-liner-rs22-v3.jpeg"}
for k, f in picks.items():
    dest = os.path.join(ROOT, f"src/assets/img/windows/graber-pleated-shades-{k}.jpg")
    if os.path.exists(dest): print("  photo exists, left alone:", dest); continue
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, f), "--out", dest], capture_output=True, check=True)

out = os.path.join(ROOT, "scripts/graber_products/out")
os.makedirs(out, exist_ok=True)
json.dump({"source": "Graber Designer US list prices, Pleated Shades, effective November 2026", "product": product, "grids": grids},
          open(os.path.join(out, "graber-pleated-shades.json"), "w"), indent=1, ensure_ascii=False)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors,", len(missing), "without a swatch picture")
for x in missing: print("  no swatch:", x)
for m in materials: print(" ", m["id"], "|", m["group"], "|", m["label"], "|", m["grid"], "|", len(m["colors"]), "|", m["max_w"], "x", m["max_h"], "| sqft", m.get("max_sqft"), "| liner" if m["id"] in liner_ids else "")
print("cordless", CORDLESS, "top-down/bottom-up", TDBU, "privacy liner", LINER)
