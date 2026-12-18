"""Build scripts/alta_products/alta-roller-shades.json, Alta's roller shades and solar screens, for import-alta.py.

Usage (from the repo folder):
  python3 -I scripts/alta_products/alta-roller-shades.py ~/Downloads/Alta_-_Price_Guide_US_-_OCT_2026.pdf \
      ~/Downloads/Roller_Shades_-_Product_Specifications_Guide_US_-_OCT_2026.pdf

What it reads:
- Price guide, "Roller Shade Collection": the ARL-0..8 fabric grids and ASN-1..6 screen grids, and the
  fabric names listed beside each grid.
- Roller spec guide: collection codes and opacity (pages 1-3), colors (color charts, pages 5-9), and for each
  fabric its "Continuous Loop Control & Automation" page: the widest it is made without turning the fabric
  (max width non-railroaded) and the compatibility chart, a picture of 6" x 6" cells. Cells tinted green,
  blue, yellow, or orange (tube zones A, B, C) are made with the chain loop, the BLISS rechargeable motor,
  and the 4" fascia. Pink and gray cells (open roll only, or AC motors) and blank cells are not sold here.

Each fabric gets its own copy of its price grid on a finer size scale (every 6", plus the price brackets and
the fabric's widest size), with the sizes Alta doesn't make for that fabric left empty (null). Fabrics with
the same grid and the same chart share one copy, coded like "ARL-3.2".
Needs pdfplumber, pymupdf, numpy, Pillow, and pdftotext.
"""
import io, json, math, os, re, subprocess, sys
import numpy as np
import pdfplumber
import pymupdf
from PIL import Image

price_pdf, spec_pdf = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alta-roller-shades.json")
SLUG = "alta-roller-shades"


def layout(pdf, first=None, last=None):
    cmd = ["pdftotext", "-layout"] + (["-f", str(first), "-l", str(last)] if first else []) + [pdf, "-"]
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def norm(s):
    return re.sub(r"[^a-z0-9%]", "", s.lower())


# --- Price grids, read by column position (same method as import-alta.py) ---
GCODE = re.compile(r"^(ARL-\d|ASN-\d)$")
def num(t):
    return int(t.replace("$", "").replace('"', "").replace(",", "")) if re.fullmatch(r"\$?[\d,]+\"?", t) else None

grids, fixed = {}, []
with pdfplumber.open(price_pdf) as pdf:
    for page in pdf.pages:
        txt = page.extract_text() or ""
        if not re.search(r"\b(ARL|ASN)-\d\b", txt) or "WIDTH" not in txt: continue
        words = page.extract_words(x_tolerance=1.5)
        lines = []
        for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
            if lines and abs(lines[-1][0] - w["top"]) < 3: lines[-1][1].append(w)
            else: lines.append([w["top"], [w]])
        for L in lines: L[1].sort(key=lambda w: w["x0"])
        i = 0
        while i < len(lines):
            code = next((w["text"] for w in lines[i][1][:2] if GCODE.match(w["text"])), None)
            if not code or code in grids: i += 1; continue
            j = i
            while j < len(lines) and not any(w["text"] == "WIDTH" for w in lines[j][1]): j += 1
            if j >= len(lines): break
            cols = [(num(w["text"]), w["x1"]) for w in lines[j][1] if num(w["text"]) is not None]
            rows, k = {}, j + 1
            while k < len(lines):
                t = lines[k][1]
                txt = " ".join(w["text"] for w in t)
                if txt.startswith("Notes") or "Alta Window Fashions" in txt or "•" in txt or any(GCODE.match(w["text"]) for w in t[:2]): break
                ns = [w for w in t if num(w["text"]) is not None]
                if ns and ns[0]["x0"] < cols[0][1] - 25:
                    row = {}
                    for w in ns[1:]:
                        c = min(cols, key=lambda c: abs(c[1] - w["x1"]))
                        if abs(c[1] - w["x1"]) < 14: row[c[0]] = num(w["text"])
                    if row: rows[num(ns[0]["text"])] = row   # skips footnote markers
                k += 1
            widths, heights = [c[0] for c in cols], sorted(rows)
            p = [[rows[h].get(w) for w in widths] for h in heights]
            # Never charge less for a bigger shade: take the larger of the cell, the one left, and the one above.
            for r in range(len(p)):
                for c in range(len(widths)):
                    v = p[r][c]
                    if v is None: continue
                    m = max([v] + ([p[r][c - 1]] if c and p[r][c - 1] else []) + ([p[r - 1][c]] if r and p[r - 1][c] else []))
                    if m != v: fixed.append(f"{code} {widths[c]}x{heights[r]}: {v} -> {m}"); p[r][c] = m
            grids[code] = {"w": widths, "h": heights, "p": p}
            i = k

# Fabric names beside each grid (bullets, in two columns, above and below the grid code).
pg_text = layout(price_pdf)
s = pg_text.index("Roller Fabric Collections Price Grids", pg_text.index("Roller Fabric Collections Price Grids") + 10)
pg_text = pg_text[s:s + re.search(r"^Roller Surcharges\s*$", pg_text[s:], re.M).start()]
discontinued = re.search(r"\n\s*1\s*\n\s*Discontinued", pg_text) is not None
listed, pending = {}, []
for line in pg_text.split("\n"):
    if "WIDTH TO" in line:
        code = next((m.group(1) for l in pending for m in [re.match(r"\s*(ARL-\d|ASN-\d)\b", l)] if m), None)
        items = [b.strip() for l in pending for b in l.split("•")[1:]]
        listed[code] = [b for b in items if "%" in b or " – " in b]   # leaves out the notes
        pending = []
    elif ("•" in line or re.match(r"\s*(ARL|ASN)-\d\b", line)) and "Notes" not in line:
        pending.append(line)

def inches(t):
    m = re.match(r"(\d+)(?: (\d)/(\d))?", t)
    return int(m.group(1)) + (int(m.group(2)) / int(m.group(3)) if m.group(2) else 0)


# --- Spec guide: collections, colors ---
front = layout(spec_pdf, 1, 12)
CODE = r"(?:[A-Z]{1,2}\d{1,4}R?)"
info = {}
for m in re.finditer(r"^\s*(" + CODE + r")\s{2,}(\S.*?)\s{2,}(\d)\s{2,}(\d+(?: \d/\d)?)\"\s+.*?\s{2,}(Semi-Sheer|Light Filtering|Room Darkening|Blackout|Vinyl|\d+% Openness)\s", front, re.M):
    info[m.group(1)] = {"name": m.group(2).strip(), "pg": int(m.group(3)), "roll": inches(m.group(4)), "opacity": m.group(5)}
cc = front[front.index("SCREEN COLOR CHART"):]
cc = cc[:cc.find("FLAME-RETARDANT")] if "FLAME-RETARDANT" in cc else cc
COMP = r"(?:White|Vanilla|Black|Bronze|Gray/S[iI]lver)"
colors = {}
for line in cc.split("\n"):
    for m in re.finditer(r"(?<!\S)(" + CODE + r")\s{2,}(\S.*?)\s{2,}([A-Z]{0,2}\d{1,3})\s{2,}(\S.*?)\s{2,}" + COMP + r"\s{2,}" + COMP + r"\s{2,}" + COMP, line):
        if m.group(1) not in info: continue
        c = re.sub(r"\s*/\s*", "/", m.group(4).strip())
        c = {"June/Parchment": "Jute/Parchment"}.get(c, c)   # typo in the guide (P5001); the other colors are Jute/...
        if c not in colors.setdefault(m.group(1), []): colors[m.group(1)].append(c)

# --- Spec guide: size charts, one page per fabric (some pages cover several fabrics or a few colors) ---
LABELS = list(range(36, 169, 6))
REF = {"g": (216, 232, 199), "b": (206, 212, 236), "y": (243, 238, 168), "o": (248, 216, 188),
       "p": (242, 218, 232), "x": (217, 217, 217), "w": (255, 255, 255), "k": (0, 0, 0)}
OK = set("gbyo")

def _lines(frac, thr):
    out = []
    for i, f in enumerate(frac):
        if f > thr:
            if out and i - out[-1][-1] <= 1: out[-1].append(i)
            else: out.append([i])
    return [sum(c) / len(c) for c in out if len(c) <= 4]

def _fit(cands, n=23):
    """Start and spacing of n evenly spaced grid lines, from the lines found (some may be missing)."""
    g = float(np.median([b - a for a, b in zip(cands, cands[1:]) if 15 < b - a < 200]))
    best = None
    for c in cands:
        for e in cands:
            k = round((e - c) / g)
            if k < 5 or abs((e - c) / k - g) > 0.1 * g: continue
            s_ = (e - c) / k
            score = sum(any(abs(z - (c + j * s_)) < 0.12 * s_ for z in cands) for j in range(n + 1))
            if best is None or score > best[0] or (score == best[0] and c < best[1]): best = (score, c, s_)
    return best[1], best[2]

def chart_cells(img):
    a = np.asarray(img.convert("RGB")).astype(int)
    H, W, _ = a.shape
    dark = a.sum(axis=2) < 590
    x0, sx = _fit(_lines(dark[int(H * 0.25):, :].mean(axis=0), 0.5))
    body = dark[:, int(x0):int(x0 + 23 * sx)]
    open_ = (a.sum(axis=2)[:, int(x0):int(x0 + 23 * sx)] < 150).mean(axis=0) < 0.3   # skip blacked-out columns
    y0, sy = _fit(_lines(body[:, open_].mean(axis=1), 0.45))
    res = {}
    for r in range(23):
        for c in range(23):
            xa, xb = int(x0 + c * sx + 4), int(x0 + (c + 1) * sx - 4)
            ya, yb = int(y0 + r * sy + 4), int(y0 + (r + 1) * sy - 4)
            p = a[ya:yb, xa:xb].reshape(-1, 3)
            keep = p[(p.max(axis=1) >= 195) & ~((p[:, 0] > 180) & (p[:, 1] < 120))]  # no lines, letters, red box
            if len(keep) < 5: keep = p
            col = np.median(keep, axis=0)
            res[(LABELS[c], LABELS[r])] = min(REF, key=lambda k: sum((col[i] - REF[k][i]) ** 2 for i in range(3)))
    return res

doc = pymupdf.open(spec_pdf)
HEAD = re.compile(r"^\s*(" + CODE + r")\s{2,}(\S.*?)\s{2,}(\d+(?: \d/\d)?)\s{2,}(\d+|NA)", re.M)
charts, maxw, decoded, chart_pages = {}, {}, [], {}

# On a few pages the header table's font has its own letter codes (pdftotext and pymupdf both give symbols).
# The column titles are known words, so they give most letters; the rest of the fabric's code and name are
# matched against the collection list, and its widest size is taken as its roll width.
TITLES = ["Collection", "Code", "Collection Name", "Max Width ", "Non-Railroaded **", "(inches)", "Max Width ",
          "Railroaded", "(inches)", "Available with Seam "]
def scrambled_head(page):
    ws = [w[4] for w in page.get_text("words") if w[1] < 90]
    if "AUTOMATION" not in ws: return []
    ws = ws[ws.index("AUTOMATION") + 1:]
    titles = [b + " " if len(a) == len(b) + 1 else b for a, b in zip(ws, TITLES)]   # words may carry the space
    if len(ws) < len(TITLES) + 2 or any(len(a) != len(b) for a, b in zip(ws, titles)): return []
    key = {}
    for a, b in zip(ws, titles):
        for x, y in zip(a, b): key[x] = y
    def fits(garbled, plain):   # same symbol, same letter; different symbols, different letters
        if len(garbled) != len(plain): return False
        m, used = dict(key), {}
        for g, p in zip(garbled, plain):
            if m.setdefault(g, p) != p or used.setdefault(p, g) != g and g not in key: return False
        return True
    gc, gn = ws[len(TITLES)], ws[len(TITLES) + 1]
    hits = [k for k, v in info.items() if fits(gc + "|" + gn, k + "|" + v["name"] + " ") or fits(gc + "|" + gn, k + "|" + v["name"])]
    return [(hits[0], info[hits[0]]["roll"])] if len(hits) == 1 else []

for n, page in enumerate(doc):
    t = page.get_text()
    if "PRODUCT SIZE SPECIFICATIONS" not in t or "CONTINUOUS LOOP CONTROL & AUTOMATION" not in t: continue
    heads = [(m.group(1), inches(m.group(3))) for m in HEAD.finditer(layout(spec_pdf, n + 1, n + 1)) if m.group(1) in info]
    if not heads:
        heads = scrambled_head(page)
        decoded.append((n + 1, heads))
    if not heads:
        print(f"  WARNING: spec page {n + 1}: no fabric code found, chart skipped"); continue
    ims = sorted(page.get_image_info(xrefs=True), key=lambda im: im["bbox"][1])
    if not ims or ims[0]["bbox"][1] > page.rect.height / 2:
        print(f"  WARNING: spec page {n + 1}: no chart picture found"); continue
    pix = pymupdf.Pixmap(doc, ims[0]["xref"])
    if pix.n - pix.alpha != 3: pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    try:
        cells = chart_cells(Image.open(io.BytesIO(pix.tobytes("png"))))
    except Exception as e:
        print(f"  WARNING: spec page {n + 1}: could not read the chart ({e!r}), {heads} left out"); continue
    ok = {k for k, v in cells.items() if v in OK}
    for code, mw in heads:
        charts[code] = charts[code] & ok if code in charts else ok   # several pages (by color): keep what all allow
        maxw[code] = min(mw, maxw.get(code, 999))
        chart_pages.setdefault(code, []).append(n + 1)

# --- Materials: every fabric listed beside a grid, with its colors and size chart ---
by_name = {norm(v["name"]): k for k, v in info.items()}
if norm("Blackout - Solid") in by_name: by_name[norm("Blackout Solid")] = by_name[norm("Blackout - Solid")]
GROUPS = ["Light filtering", "Room darkening", "Blackout", "Solar screen"]
materials, problems, skipped = [], [], []
for code in sorted(listed, key=lambda c: (c[:3] == "ASN", c)):
    for b in listed[code]:
        foot = re.search(r"\s(\d)$", b)
        name = re.sub(r"\s\d$", "", b)
        if foot and discontinued: skipped.append(f"{name} ({code}, discontinued, while supplies last)"); continue
        if " – " in name:
            kind, name = name.split(" – ", 1)
            group = {"Light Filtering": "Light filtering", "Room Darkening": "Room darkening"}.get(kind, "Blackout")
        else:
            group = "Solar screen"
        fid = by_name.get(norm(name))
        if not fid: problems.append(f"{code}: no spec collection for {b!r}"); continue
        if info[fid]["pg"] != int(code[-1]): problems.append(f"{fid} {name}: spec says price group {info[fid]['pg']}, price guide lists it in {code}")
        if fid not in charts: problems.append(f"{fid} {name}: no size chart"); continue
        if not colors.get(fid): problems.append(f"{fid} {name}: no colors"); continue
        label = {"Blackout - Solid": "Vinyl Blackout", "URBAN Room Darkening": "Urban Room Darkening"}.get(info[fid]["name"], info[fid]["name"])
        materials.append({"id": fid, "label": label, "group": group, "base": code, "colors": colors[fid]})

def c6(x):
    return max(36, int(math.ceil(x / 6 - 1e-9)) * 6)

out_grids, shared, keep = {}, {}, []
for m in materials:
    base = m.pop("base")
    g, ok, mw = grids[base], charts[m["id"]], maxw[m["id"]]
    ws = sorted({w for w in g["w"] + LABELS + [mw] if w <= min(mw, g["w"][-1])})
    hs = sorted({h for h in g["h"] + LABELS if h <= g["h"][-1]})
    def price(w, h):
        if (c6(w), c6(h)) not in ok: return None
        wi = next(i for i, x in enumerate(g["w"]) if x >= w)
        hi = next(i for i, x in enumerate(g["h"]) if x >= h)
        return g["p"][hi][wi]
    p = [[price(w, h) for w in ws] for h in hs]
    while p and all(v is None for v in p[-1]): p.pop(); hs = hs[:-1]          # trim sizes never made
    while ws and p and all(r[-1] is None for r in p): ws = ws[:-1]; p = [r[:-1] for r in p]
    if not p or p[0][0] is None: problems.append(f"{m['id']}: smallest size not made? left out"); continue
    ws = [int(x) if x == int(x) else x for x in ws]
    key = json.dumps([base, ws, hs, p])
    if key not in shared:
        shared[key] = f"{base}.{sum(1 for k in shared.values() if k.startswith(base + '.')) + 1}"
        out_grids[shared[key]] = {"w": ws, "h": hs, "p": p}
    m["grid"] = shared[key]
    keep.append(m)
materials = keep
materials.sort(key=lambda m: (GROUPS.index(m["group"]), (int(m["label"].split("%")[0]) if m["group"] == "Solar screen" else 0), m["label"]))
for m in materials:   # key order like the other products
    m.update({k: m.pop(k) for k in ("label", "group", "grid", "colors")})

product = {
    "slug": SLUG, "name": "Roller Shades",
    "image": "/assets/img/windows/alta-roller-shades-1.jpg",
    "images": ["/assets/img/windows/alta-roller-shades-1.jpg", "/assets/img/windows/alta-roller-shades-2.jpg"],
    "blurb": "Clean, simple roller shades in light-filtering, room-darkening, and blackout fabrics, plus solar screens that cut glare and keep your view. A beaded chain loop raises and lowers them, or add a rechargeable motor.",
    "material_label": "Fabric", "min_w": 12, "min_h": 12, "materials": materials, "kind": "shade", "height_rule": "longest",
    "depth": 'at least 1-3/8" deep (3-3/8" with the fascia). For the shade to sit fully inside, flush with the frame: 2-1/8" to 4", depending on the shade size (4-3/16" with the fascia).',
    "color_note": "The chain, bottom bar, and fascia come in a color matched to the fabric.",
    "options": [
        {"key": "side", "label": "Controls", "choices": [
            {"v": "r", "label": "Controls on the right", "add": 0},
            {"v": "l", "label": "Controls on the left", "add": 0}]},
        # Price guide PG-72: medium & large curved cassette, square cassette, and 3", 4", 5" fascias, by width.
        # Only the 4" fascia fits every size the chart allows with the chain loop (zones A-C).
        {"key": "top", "label": "Top", "choices": [
            {"v": "or", "label": "Open roll, no valance (included)", "add": 0},
            {"v": "f4", "label": '4" fascia valance', "add": {"rules": [[48, 168, 102], [84, 168, 152], [144, 168, 252], [168, 168, 308]]}}]},
        # BLISS Automation 2.0 IRB (Li-Ion, rechargeable) roller motor, price guide PG-73.
        # Rules are [width to, height to, list $]; the first that fits applies.
        {"key": "motor", "label": "Motor", "choices": [
            {"v": "n", "label": "No motor", "add": 0, "quiet": True},
            {"v": "m", "label": "Motorized, rechargeable battery", "add": {
                "motor": [[30, 60, 275], [168, 60, 325], [48, 168, 325], [168, 168, 375]]}}]},
        {"key": "remote", "label": "Remote", "needs": "motor", "choices": [
            {"v": "n", "label": "No remote (I have one)", "add": 0, "quiet": True},
            {"v": "w", "label": "5-channel remote, white", "add": 50},
            {"v": "b", "label": "5-channel remote, black", "add": 50}]},
        {"key": "charger", "label": "Charger", "needs": "motor", "choices": [
            {"v": "n", "label": "No charger (I have one)", "add": 0, "quiet": True},
            {"v": "c10", "label": "Plug-in charger, 10 ft cord", "add": 30},
            {"v": "c16", "label": "Plug-in charger, 16 ft cord", "add": 35}]}],
}
json.dump({"product": product, "grids": out_grids}, open(OUT, "w"), indent=1)

print(len(materials), "fabrics,", sum(len(m["colors"]) for m in materials), "colors,", len(out_grids), "grids from", sorted(grids))
for f in fixed: print("  adjusted", f)
for s_ in skipped: print("  skipped", s_)
for p_ in problems: print("  CHECK", p_)
for n, h in decoded: print("  decoded scrambled header, page", n, h)
unused = sorted(set(charts) - {m["id"] for m in materials})
if unused: print("  charts for fabrics not in the price guide:", unused)
for m in materials: print(f"  {m['id']:7} {m['label']:32} {m['group']:16} {m['grid']:8} maxW {maxw[m['id']]:6} pages {chart_pages[m['id']]}")
