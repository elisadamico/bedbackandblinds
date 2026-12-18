"""Alta SoftStyle cellular shades for online ordering: writes alta-softstyle-shades.json next to
this file, which scripts/import-alta.py folds into src/_data/alta.json.

Usage (from the repo folder):
  python3 -I scripts/alta_products/alta-softstyle-shades.py \
      ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/SoftStyle_Shades_-_Product_Specifications_Guide_US_-_OCT_2026.pdf \
      ["~/Downloads/Honeycomb Shades.pdf"]

The optional third PDF is a print of Alta's honeycomb web page (it also shows SoftStyle). When given,
the SoftStyle swatch pictures are cut from it into src/assets/img/alta/softstyle/ and listed in
scripts/alta_swatches/alta-softstyle-shades.json. That step needs tesseract (OCR) and Pillow.

Prices: grids ASC-1 to ASC-10 and ASC-HPLT1/2 ("SoftStyle Price Grids (By Fabric)"); option charges
from "SoftStyle Surcharges" and the BLISS Automation 2.0 IRB (Li-Ion) motor table for SoftStyle.
"""
import json, os, re, subprocess, sys
import pdfplumber, pymupdf

price_pdf, spec_pdf = sys.argv[1], sys.argv[2]
page_pdf = sys.argv[3] if len(sys.argv) > 3 else None
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SLUG = "alta-softstyle-shades"

# --- Price grids (same column-position method as import-alta.py) ---
CODE = re.compile(r"^ASC-(\d+|HPLT\d)$")
def num(t):
    return int(t.replace("$", "").replace('"', "").replace(",", "")) if re.fullmatch(r"\$?[\d,]+\"?", t) else None

def read_grids(pdf_path, code_re, page_re):
    pages = [i for i, p in enumerate(pymupdf.open(pdf_path)) if re.search(page_re, p.get_text())]
    grids, fixes = {}, []
    with pdfplumber.open(pdf_path) as pdf:
        for pi in pages:
            words = pdf.pages[pi].extract_words(x_tolerance=1.5)
            lines = []
            for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
                if lines and abs(lines[-1][0] - w["top"]) < 3: lines[-1][1].append(w)
                else: lines.append([w["top"], [w]])
            for L in lines: L[1].sort(key=lambda w: w["x0"])
            i = 0
            while i < len(lines):
                toks = lines[i][1]
                code = next((w["text"] for w in toks[:2] if code_re.match(w["text"])), None)
                if not code and toks[0]["text"] in ("ASC-", "ASH-"):  # "ASC-" and "HPLT1" sit on separate lines
                    code = next((toks[0]["text"] + lines[j][1][0]["text"] for j in range(i + 1, min(i + 4, len(lines)))
                                 if code_re.match(toks[0]["text"] + lines[j][1][0]["text"])), None)
                if not code or code in grids: i += 1; continue
                j = i
                while j < len(lines) and not any(w["text"] == "WIDTH" for w in lines[j][1]): j += 1
                if j >= len(lines): break
                head = lines[j][1]
                cols = [(num(w["text"]), w["x1"]) for w in head if num(w["text"]) is not None]
                rows, k = {}, j + 1
                while k < len(lines):
                    t = lines[k][1]
                    txt = " ".join(w["text"] for w in t)
                    if code_re.match(t[0]["text"]) or t[0]["text"] in ("ASC-", "ASH-", "•") or txt.startswith("Notes") \
                            or "Alta Window Fashions" in txt: break
                    ns = [w for w in t if num(w["text"]) is not None]
                    if ns and ns[0]["x0"] < cols[0][1] - 25:
                        row = {}
                        for w in ns[1:]:
                            c = min(cols, key=lambda c: abs(c[1] - w["x1"]))
                            if abs(c[1] - w["x1"]) < 14: row[c[0]] = num(w["text"])
                        rows[num(ns[0]["text"])] = row
                    k += 1
                widths, heights = [c[0] for c in cols], sorted(rows)
                p = [[rows[h].get(w) for w in widths] for h in heights]
                # Never charge less for a bigger shade: larger of the cell, the one left, and the one above.
                for r in range(len(p)):
                    for c in range(len(widths)):
                        v = p[r][c]
                        if v is None: continue
                        m = max([v] + ([p[r][c - 1]] if c and p[r][c - 1] else []) + ([p[r - 1][c]] if r and p[r - 1][c] else []))
                        if m != v: fixes.append(f"{code} {widths[c]}x{heights[r]}: {v} -> {m}"); p[r][c] = m
                grids[code] = {"w": widths, "h": heights, "p": p}
                i = k
    return grids, fixes

grids, fixes = read_grids(price_pdf, CODE, r"ASC-(\d|\s*HPLT)")

# Which fabric codes each grid prices, from the bullets beside each grid code.
text = subprocess.run(["pdftotext", "-layout", price_pdf, "-"], capture_output=True, text=True).stdout
start = text.index("SoftStyle Price Grids (By Fabric)\n")
end = re.search(r"\nSoftStyle Surcharges, Design\s*\n", text[start:]).start() + start
lines = text[start:end].splitlines()
grid_of, cur = {}, None
for i, line in enumerate(lines):
    m = re.match(r"\s*(ASC-\S*)", line)
    if m:
        cur = m.group(1)
        if cur == "ASC-" and i + 1 < len(lines) and lines[i + 1].split():  # "ASC-" / "HPLT1" on two lines
            cur += lines[i + 1].split()[0]
    if "WIDTH TO" in line: cur = None
    for fc in re.findall(r"\(([A-Z]{1,3}\d*)[,)]", line):
        if cur and CODE.match(cur): grid_of[fc] = cur

# --- Fabrics and colors from the spec guide's color charts ---
spec = subprocess.run(["pdftotext", "-layout", spec_pdf, "-"], capture_output=True, text=True).stdout
colors = {}
for m in re.finditer(r"\b(S\d\d|HP[FR])\s+(\d{3,4})\s+([A-Z][A-Za-z'.\- ]*?(?: \(Yellow\))?)\s*\*?\s{2,}\d{3}\b", spec):
    c = m.group(3).replace(" (Yellow)", "").strip()  # "Pale White (Yellow)" on the 1-1/4" chart
    if c not in colors.setdefault(m.group(1), []): colors[m.group(1)].append(c)
# The Subdue Blackout (S61) chart is in a font pdftotext can't decode; read off the Oct 2026 guide.
if not colors.get("S61"):
    colors["S61"] = ["Birdbath", "Goose Down", "Gray Gust", "Ice Princess", "Pristine Palace"]

FABRICS = [  # id, label, light level (label carries the light level so order names are unambiguous)
    ("S11", '9/16" single cell', "Light filtering"),
    ("S21", '3/4" single cell', "Light filtering"),
    ("S31", "Double cell", "Light filtering"),
    ("S41", '1-1/4" single cell', "Light filtering"),
    ("S50", 'Beginnings 3/4" single cell', "Light filtering"),
    ("S51", "Beginnings double cell", "Light filtering"),
    ("HPF", '2" hybrid pleat', "Light filtering"),
    ("S13", '9/16" single cell, blackout', "Blackout"),
    ("S23", '3/4" single cell, blackout', "Blackout"),
    ("S32", "Double cell, blackout", "Blackout"),
    ("S43", '1-1/4" single cell, blackout', "Blackout"),
    ("S61", 'Subdue 3/4" single cell, blackout', "Blackout"),
    ("HPR", '2" hybrid pleat, blackout', "Blackout"),
]
materials = []
for fid, label, group in FABRICS:
    if fid not in grid_of or grid_of[fid] not in grids:
        sys.exit(f"no price grid found for {fid}")
    if not colors.get(fid): sys.exit(f"no colors found for {fid}")
    materials.append({"id": fid, "label": label, "group": group, "grid": grid_of[fid], "colors": colors[fid]})
unknown = set(grid_of) - {f[0] for f in FABRICS}
if unknown: print("  price guide lists fabrics not offered here:", sorted(unknown))

product = {
    "slug": SLUG, "name": "SoftStyle Shades",
    "image": f"/assets/img/windows/{SLUG}-1.jpg",
    "images": [f"/assets/img/windows/{SLUG}-1.jpg", f"/assets/img/windows/{SLUG}-2.jpg"],
    "blurb": "Soft cellular shades that help insulate your windows, in single cell, double cell, and hybrid pleat styles. Light-filtering or blackout, cordless, and made to your measurements.",
    "material_label": "Fabric", "min_w": 14, "min_h": 12, "kind": "shade", "height_rule": "longest",
    "depth": 'at least 3/4" deep, or 1-5/8" for 1-1/4" cell fabrics. For the shade to sit fully inside, flush with the frame: 2-1/8" (3" for 1-1/4" cells).',
    "color_note": "Pale White has a slight yellow hue.",
    "materials": materials,
    "options": [
        {"key": "lift", "label": "Lift", "choices": [
            {"v": "cl", "label": "Cordless (included, up to 84\" tall)", "name": "Cordless", "add": 0, "limit": {"h": 84, "unless": {"key": "motor", "v": "m"}}},
            {"v": "td", "label": "Top-down/bottom-up, cordless (up to 84\" tall)", "name": "Top-down/bottom-up, cordless", "add": 106, "limit": {"h": 84, "unless": {"key": "motor", "v": "m"}}}]},
        # BLISS Automation 2.0 rechargeable (IRB Li-Ion) motor, SoftStyle table. Rules are
        # [width to, height to, list $]; the first that fits applies. TDBU adds $50.
        {"key": "motor", "label": "Motor", "choices": [
            {"v": "n", "label": "No motor", "add": 0, "quiet": True},
            {"v": "m", "label": "Motorized, rechargeable battery", "add": {
                "motor": [[30, 60, 275], [120, 60, 325], [48, 108, 325], [120, 108, 375]],
                "with": {"key": "lift", "v": "td", "add": 50}}}]},
        {"key": "remote", "label": "Remote", "needs": "motor", "choices": [
            {"v": "n", "label": "No remote (I have one)", "add": 0, "quiet": True},
            {"v": "w", "label": "5-channel remote, white", "add": 50},
            {"v": "b", "label": "5-channel remote, black", "add": 50}]},
        {"key": "charger", "label": "Charger", "needs": "motor", "choices": [
            {"v": "n", "label": "No charger (I have one)", "add": 0, "quiet": True},
            {"v": "c10", "label": "Plug-in charger, 10 ft cord", "add": 30},
            {"v": "c16", "label": "Plug-in charger, 16 ft cord", "add": 35}]}],
}

# Sanity checks on the option charges, so a new price guide that changes them gets noticed.
sur = text[end:end + 6000]
for label, want in (("Top-Down & TDBU", 106),):
    m = re.search(re.escape(label) + r"\s+\$(\d+)", sur)
    if not m or int(m.group(1)) != want: print(f"  CHECK: '{label}' is no longer ${want} in the price guide")
bliss = text[text.index("IRB* (Li-Ion)1,2 SoftStyle"):][:900] if "IRB* (Li-Ion)1,2 SoftStyle" in text else ""
if not all(f"${v}" in bliss for v in (275, 325, 375)) or "TDBU has an additional surcharge of $50" not in bliss:
    print("  CHECK: the SoftStyle BLISS IRB motor table changed; update the motor rules")

used = {m["grid"] for m in materials}
out = {"product": product, "grids": {k: grids[k] for k in sorted(used)}}
json.dump(out, open(os.path.join(HERE, SLUG + ".json"), "w"), indent=1, ensure_ascii=False)
print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors, grids", sorted(used))
for f in fixes:
    if f.split()[0] in used: print("  adjusted", f)

# --- Swatch pictures from the printed web page (optional) ---
if page_pdf:
    import io, difflib
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    tmp = os.environ.get("TMPDIR", "/tmp").rstrip("/") + "/softstyle-ocr"
    os.makedirs(tmp, exist_ok=True)
    doc = pymupdf.open(page_pdf)
    jobs = []
    for n, p in enumerate(doc):
        for k, inf in enumerate(p.get_image_info(xrefs=True)):
            x0, y0, x1, y1 = inf["bbox"]
            if inf["width"] != 360 or x1 - x0 < 50: continue
            clip = pymupdf.Rect(x0, y1 + 1, x1, min(y1 + 45, p.rect.y1))
            if clip.height <= 3: continue
            f = f"{tmp}/l{n}_{k}.png"
            p.get_pixmap(clip=clip, dpi=300).save(f)
            jobs.append((inf["xref"], f))
    def ocr(j):
        return subprocess.run(["tesseract", j[1], "-", "--psm", "6"], capture_output=True, text=True).stdout
    with ThreadPoolExecutor(8) as ex: labels = list(ex.map(ocr, jobs))
    want = {m["id"]: m["colors"] for m in materials}
    outdir = os.path.join(REPO, "src/assets/img/alta/softstyle")
    os.makedirs(outdir, exist_ok=True)
    sw, fuzzy = {}, []
    for (xref, _), t in zip(jobs, labels):
        lines = [l for l in t.splitlines() if l.strip()]
        if len(lines) < 2: continue
        m = re.match(r"\W*([S$5]\d\d|HP[FR])\s*[-–—]", lines[0])
        if not m: continue
        fid = "S" + m.group(1)[1:] if m.group(1)[0] in "$5" else m.group(1)
        if fid not in want: continue
        cm = next((re.match(r"\s*[0-9OoIl]{2,5}\s*[-–—]\s*([A-Za-z][A-Za-z'/& .-]+?)\s*$", l) for l in lines[1:3]
                   if re.match(r"\s*[0-9OoIl]{2,5}\s*[-–—]\s*[A-Za-z]", l)), None)
        if not cm: continue
        col = re.sub(r"\s+Yellow$", "", cm.group(1).strip())
        if col not in want[fid]:
            cand = difflib.get_close_matches(col, want[fid], 1, 0.75)
            if not cand: continue
            fuzzy.append((fid, col, cand[0])); col = cand[0]
        if col in sw.get(fid, {}): continue
        fn = f"{fid}-{re.sub(r'[^a-z0-9]+', '-', col.lower()).strip('-')}.jpg"
        im = Image.open(io.BytesIO(doc.extract_image(xref)["image"])).convert("RGB")
        w, h = im.size; s = min(w, h)
        im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((160, 160), Image.LANCZOS) \
            .save(os.path.join(outdir, fn), quality=82)
        sw.setdefault(fid, {})[col] = "/assets/img/alta/softstyle/" + fn
    json.dump({"source": os.path.basename(page_pdf) + " (altawindowfashions.com honeycomb shades page)", "swatches": sw},
              open(os.path.join(os.path.dirname(HERE), "alta_swatches", SLUG + ".json"), "w"), indent=1)
    print("swatches", sum(len(v) for v in sw.values()), "of", sum(len(v) for v in want.values()))
    if fuzzy: print("  matched by spelling:", fuzzy)
    print("  no picture:", [(m, c) for m, cs in want.items() for c in cs if c not in sw.get(m, {})])
