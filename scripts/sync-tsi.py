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
    models = {}
    for r in recs:
        if r.get("attributeSetName") != "Mattresses" or r.get("status") != "Active":
            continue
        size = SIZES.get(attr(r, "Size") or "")
        msrp = next((p["price"] for p in r.get("currentPricePoints") or [] if p.get("name") == "MSRP"), None)
        if not size or not msrp:
            continue
        name = r["name"].strip()
        for s in sorted(SIZES, key=len, reverse=True):
            if name.endswith(" " + s):
                name = name[: -len(s) - 1].strip(); break
        m = models.setdefault(" ".join(name.lower().split()), {"name": name, "brand": r.get("brandName"),
                              "pricing": attr(r, "Pricing Structure") or "", "sizes": {}})
        m["sizes"][size] = msrp
    if len(models) < 10:
        print("Only %d models came back; keeping %s" % (len(models), OUT)); return
    out = {"note": "Written by scripts/sync-tsi.py from Tempur Sealy's S1 product API. Don't edit by hand.",
           "updated": datetime.date.today().isoformat(), "models": dict(sorted(models.items()))}
    old = open(OUT).read() if os.path.exists(OUT) else ""
    new = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    if json.loads(old or "{}").get("models") != out["models"]:
        open(OUT, "w").write(new); print("Updated", OUT, "with", len(models), "models")
    else:
        print("No price changes")

main()
