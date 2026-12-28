"""Pull Tempur Sealy's product data (S1 API) and save mattress prices to src/_data/tsi.json.

    python3 scripts/sync-tsi.py

The API key comes from the S1_API_KEY environment variable (GitHub Actions secret) or,
on the Mac, from the Keychain item "s1-api". It is never written to a file.
Products in products.yml with a `tsi:` name take their mattress prices from this file
when the build runs (see eleventy.config.js), unless Tempur Sealy marks them Non-MAPP
(Golden Elegance), whose prices the store sets itself.
If the API fails or returns nothing, the existing tsi.json is kept.
"""
import json, os, ssl, subprocess, sys, urllib.request, datetime

URL = "https://api.s1data.com/product/search"
BRANDS = [4357, 4358]  # Tempur-Pedic, Sealy
OUT = "src/_data/tsi.json"
SIZES = {"Twin": "Twin", "Twin Long": "Twin XL", "Twin Xl": "Twin XL", "Twin XL": "Twin XL", "Full": "Full", "Double": "Full",
         "Queen": "Queen", "King": "King", "Cal King": "California King", "Split Cal King": "Split California King half"}

def key():
    k = os.environ.get("S1_API_KEY")
    if not k and sys.platform == "darwin":
        k = subprocess.run(["security", "find-generic-password", "-s", "s1-api", "-w"], capture_output=True, text=True).stdout
    return (k or "").strip()

# The Mac's python.org Python has no certificate list of its own; use the system's.
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem") if os.path.exists("/etc/ssl/cert.pem") else None

def fetch(k):
    recs, page = [], 1
    while page <= 20:
        body = json.dumps({"Paging": {"Page": page, "PageSize": 100}, "Sorting": {"Field": "name", "Direction": "asc"},
                           "BrandIds": BRANDS, "Fill": True}).encode()
        req = urllib.request.Request(URL, data=body, method="POST",
                                     headers={"X-S1-ApiKey": k, "Content-Type": "application/json", "User-Agent": "bbb-site-sync"})
        with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
            d = json.load(r)
        got = d.get("records") or []
        recs += got
        if not got or page >= (d.get("meta", {}).get("paging", {}).get("totalPages") or 1):
            break
        page += 1
    return recs

def attr(r, name):
    for a in r.get("attributes") or []:
        if a.get("name") == name and a.get("values"):
            return a["values"][0]

def main():
    k = key()
    if not k:
        print("No S1 API key; keeping", OUT); return
    try:
        recs = fetch(k)
    except Exception as e:
        print("S1 API failed (%s); keeping %s" % (type(e).__name__, OUT)); return
    models, items = {}, {}
    for r in recs:
        kind = r.get("attributeSetName")
        # Everything else in our catalog (bases, foundations, pillows, sheets, protectors, toppers), by SKU.
        # products.yml picks these up with `tsi_items:` (SKU prefixes); the site lists each size and color.
        if r.get("status") == "Active" and kind != "Mattresses":
            price = next((p["price"] for p in r.get("pricePoints") or [] if p.get("name") == "MSRP"), None)
            items[r["sku"].strip()] = {"name": " ".join(r["name"].split()), "size": (attr(r, "Size") or "").strip(),
                                       "color": (attr(r, "Color") or "").strip(), "price": price}
        if r.get("status") != "Active" or (kind not in ("Mattresses", "Adjustable Bed Frames") and "Ergo" not in r.get("name", "")):
            continue
        size = SIZES.get(attr(r, "Size") or "")
        # The regular price (pricePoints), so a sale shows as savings and not as a new price.
        msrp = next((p["price"] for p in r.get("pricePoints") or [] if p.get("name") == "MSRP"), None)
        name = r["name"].strip()
        for s in sorted(list(SIZES) + ["Split King", "Split Queen", "California King", "Split California King"], key=len, reverse=True):
            if name.endswith(" " + s):
                name = name[: -len(s) - 1].strip(); break
        m = models.setdefault(" ".join(name.lower().split()), {"name": name, "brand": r.get("brandName"),
                              "pricing": attr(r, "Pricing Structure") or "", "sizes": {}, "promos": {}})
        if kind == "Mattresses" and size and msrp:
            m["sizes"][size] = msrp
        # Tempur Sealy's national promotions (mainland prices only): the savings on each size.
        for pr in r.get("promotions") or []:
            if "HGA" in pr.get("name", "") or not msrp or not pr.get("value") or pr.get("type") != "Promo Price":
                continue
            pname = pr["name"].replace("(Mainland)", "").replace("President's", "Presidents'").strip()
            entry = m["promos"].setdefault(pname, {"start": pr["startDate"][:10], "end": pr["endDate"][:10], "offs": []})
            off = round(msrp - pr["value"])
            if off > 0:
                entry["offs"].append(off)
    today = datetime.date.today().isoformat()
    for m in models.values():
        for pname in list(m["promos"]):
            pr = m["promos"][pname]
            if pr["end"] < today or not pr["offs"]:
                del m["promos"][pname]; continue
            pr["off"] = max(set(pr["offs"]), key=pr["offs"].count)  # the usual savings across sizes
            del pr["offs"]
    if len(models) < 10:
        print("Only %d models came back; keeping %s" % (len(models), OUT)); return
    out = {"note": "Written by scripts/sync-tsi.py from Tempur Sealy's S1 product API. Don't edit by hand.",
           "updated": datetime.date.today().isoformat(), "models": dict(sorted(models.items())),
           "items": dict(sorted(items.items()))}
    old = json.loads(open(OUT).read()) if os.path.exists(OUT) else {}
    oldm = old.get("models", {})
    notes = []
    for k, m in out["models"].items():
        o = oldm.get(k, {})
        for size, price in m["sizes"].items():
            was = (o.get("sizes") or {}).get(size)
            if was is not None and was != price:
                notes.append("- Price change: %s %s, $%g to $%g" % (m["name"], size, was, price))
        for pname, pr in m["promos"].items():
            if pname not in (o.get("promos") or {}):
                notes.append("- Sale: %s, $%g off %s, %s to %s" % (pname, pr["off"], m["name"], pr["start"], pr["end"]))
            elif (o["promos"][pname]) != pr:
                notes.append("- Sale changed: %s on %s, now $%g off, %s to %s" % (pname, m["name"], pr["off"], pr["start"], pr["end"]))
    # Models added to or dropped from our catalog (it follows our floor models). The site shows a
    # Tempur-Pedic or Sealy mattress only while its `tsi:` name is here, so a new one needs a page.
    for k in out["models"]:
        if oldm and k not in oldm:
            notes.append("- New model in our catalog: %s (add it to products.yml with this tsi name to sell it)" % out["models"][k]["name"])
    for k in oldm:
        if k not in out["models"]:
            notes.append("- Model dropped from our catalog: %s (its page is now hidden)" % oldm[k]["name"])
    oldi = old.get("items", {})
    for k, it in out["items"].items():
        o = oldi.get(k)
        if oldi and not o:
            notes.append("- New item in our catalog: %s %s (SKU %s)" % (it["name"], it["size"], k))
        elif o and o.get("price") != it["price"]:
            notes.append("- Price change: %s %s, $%s to $%s" % (it["name"], it["size"], o.get("price"), it["price"]))
    for k in oldi:
        if k not in out["items"]:
            notes.append("- Item dropped from our catalog: %s %s (SKU %s)" % (oldi[k]["name"], oldi[k]["size"], k))
    if oldm != out["models"] or oldi != out["items"]:
        open(OUT, "w").write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
        print("Updated", OUT, "with", len(models), "models")
    else:
        print("No price changes")
    if notes and oldm:
        # Read by the GitHub workflow, which opens an issue so the change is noticed.
        with open("tsi-changes.md", "w") as f:
            f.write("Tempur Sealy's product data changed today. The website already uses the new numbers "
                    "for products that sync (Golden Elegance keeps the store's prices).\n\n" + "\n".join(sorted(set(notes))) + "\n")
        print("\n".join(sorted(set(notes))))

main()
