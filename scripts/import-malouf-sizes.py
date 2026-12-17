"""Build src/_data/malouf_sizes.json from Malouf's MAP price list.

Usage: python3 scripts/import-malouf-sizes.py path/to/MALOUF-PriceList-MAP.pdf

Each Malouf product in products.yml is matched by its queen SKU (or the queen
SKU of each option choice). Every size the price list has for that SKU becomes
a variant with its own SKU and minimum advertised price.
"""
import json, re, subprocess, sys
from pathlib import Path
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from malouf_pricelist import parse

ROOT = Path(__file__).resolve().parent.parent
SIZES = {"TT": "Twin", "TX": "Twin XL", "FF": "Full", "QQ": "Queen", "KK": "King",
         "CK": "California King", "SK": "Split King", "SQ": "Split Queen", "SC": "Split California King"}
ORDER = list(SIZES)

# Sizes missing from the price list, mostly taken from maloufhome.com (2026-12-17),
# with the page each came from. Kept in scripts/malouf_extra_sizes.json.
EXTRA = json.loads((Path(__file__).parent / "malouf_extra_sizes.json").read_text())

def note(label):
    """Extra words the price list puts after a size, such as (Set of 2)."""
    m = re.search(r'\(([^)]*)\)', label)
    if not m:
        return "", None
    inner = m.group(1).strip()
    if inner.lower().endswith("only"):
        colors = [c.strip() for c in inner[:-4].split(",") if c.strip()]
        return "", colors
    words = {"set of 2": "set of 2", "2 pieces": "2 pieces", "half": "one half"}
    return words.get(inner.lower(), inner.lower()), None

def match(rows, queen_sku):
    i = queen_sku.find("QQ")
    if i < 0:
        return {}
    found = {}
    for r in rows:
        t = r["sku"]
        if t[:i] != queen_sku[:i] or len(t) < i + 2:
            continue
        rest = re.escape(t[i + 2:]).replace("_", "[A-Z0-9]{1,4}")
        if not re.fullmatch(rest, queen_sku[i + 2:]):
            continue
        code = t[i:i + 2]
        if code not in SIZES:
            continue
        exact = "_" not in t
        if code in found and found[code]["exact"] and not exact:
            continue  # an exact SKU row beats a color-template row
        extra, only = note(r["size"])
        found[code] = {"exact": exact, "sku": queen_sku[:i] + code + queen_sku[i + 2:],
                       "price": r["price"], "extra": extra, "only": only}
    return found

def main(pdf):
    text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    rows = parse(text)
    products = yaml.safe_load((ROOT / "src/_data/products.yml").read_text())
    out, missing = {}, []
    for p in products:
        if p.get("brand") != "Malouf":
            continue
        opts = p.get("options")
        choices = [(None, p["sku"])] if p.get("sku") else [(c["name"], c["sku"]) for c in (opts or {}).get("choices", [])]
        variants = []
        for name, sku in choices:
            for code, v in match(rows, sku).items():
                if v["only"] and name and not any(name.lower().startswith(c.lower()) for c in v["only"]):
                    continue
                size = SIZES[code] + (f", {v['extra']}" if v["extra"] else "")
                variants.append({"size": size, "code": code, "option": name, "sku": v["sku"], "price": v["price"]})
        have = {v["sku"] for v in variants}
        variants += [{"size": SIZES[x["code"]], "code": x["code"], "option": x["option"], "sku": x["sku"], "price": x["price"]}
                     for x in EXTRA.get(p["slug"], []) if x["sku"] not in have]
        if not choices:
            choices = [(None, None)]
        if len({v["code"] for v in variants}) < 2:
            missing.append(p["slug"])
            continue
        variants.sort(key=lambda v: (ORDER.index(v["code"]), [c for c, _ in choices].index(v["option"])))
        sizes = list(dict.fromkeys(v["size"] for v in variants))
        label = p["price_label"]
        label = label[6:].capitalize() if label.startswith("Queen ") else label
        out[p["slug"]] = {
            "label": label,
            "option_label": opts["label"] if opts and not p.get("sku") else None,
            "options": [c for c, _ in choices] if opts and not p.get("sku") else None,
            "sizes": sizes,
            "min": min(v["price"] for v in variants),
            "variants": [{k: v[k] for k in ("size", "option", "sku", "price")} for v in variants],
            "default": next((i for i, v in enumerate(variants) if v["code"] == "QQ"), 0),
        }
    (ROOT / "src/_data/malouf_sizes.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(out)} products with sizes, {sum(len(v['variants']) for v in out.values())} variants")
    print("left as they are (one size, or not in the price list):", ", ".join(missing))

if __name__ == "__main__":
    main(sys.argv[1])
