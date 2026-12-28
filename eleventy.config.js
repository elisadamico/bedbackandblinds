import "./src/assets/js/alta-price.js";   // sets globalThis.altaItem, for the Google feed
import { readFileSync } from "node:fs";
import { load as loadYaml } from "js-yaml";

// The same date schedule the browser uses to pick the live sale ad.
const adSchedule = {};
new Function("window", readFileSync("src/assets/js/ad-schedule.js", "utf8"))(adSchedule);
const AD_OFFERS = "Save up to $500 on select adjustable mattress sets, buy more and save more on blinds, shades, shutters, and drapery, and get free delivery or a bed frame, free in-home setup, and free removal. For a free in-home window treatment consultation, call Donna at 563-213-1141.";

export default function (eleventyConfig) {
  // Data files can be written as YAML (src/_data/*.yml), which is easier to edit by hand.
  // products.yml: Tempur-Pedic and Sealy Posturepedic prices come from Tempur Sealy's product data
  // (src/_data/tsi.json, refreshed daily by scripts/sync-tsi.py) for every product with a `tsi:` name.
  // Golden Elegance is Non-MAPP, so the store's own prices stay. Split sizes are two of the halves.
  eleventyConfig.addDataExtension("yml", (contents, filePath) => {
    const data = loadYaml(contents);
    if (!String(filePath).endsWith("products.yml") || !Array.isArray(data)) return data;
    let tsi = {}, items = {};
    try { ({ models: tsi = {}, items = {} } = JSON.parse(readFileSync("src/_data/tsi.json", "utf8"))); } catch { return data; }
    const norm = (s) => s.toLowerCase().split(/\s+/).join(" ").trim();
    // A Tempur-Pedic or Sealy mattress shows only while Tempur Sealy's API lists it for our account
    // (our catalog follows our floor models). Skipped if the API data looks broken (under 10 models).
    if (Object.keys(tsi).length >= 10) {
      for (let i = data.length - 1; i >= 0; i--) {
        const p = data[i];
        const gone = p.tsi_items ? !Object.keys(items).some((k) => Object.keys(p.tsi_items.prefixes).some((x) => k.startsWith(x)))
          : p.type === "mattress" && /^(sealy|tempur)/i.test(p.brand || "") && !(p.tsi && tsi[norm(p.tsi)]);
        if (gone) {
          console.log(`[tsi] hiding ${p.slug}: not in Tempur Sealy's API for our account`);
          data.splice(i, 1);
        }
      }
    }
    for (const p of data) {
      const m = p.tsi && tsi[norm(p.tsi)];
      if (!m || /non-?mapp/i.test(m.pricing) || p.tsi_prices === false || !p.size_prices) continue;
      const half = { "Split King": m.sizes["Twin XL"], "Split California King": m.sizes["Split California King half"] };
      for (const r of p.size_prices) {
        const price = m.sizes[r.size] ?? (half[r.size] && half[r.size] * 2);
        if (price && price !== r.mattress) { console.log(`[tsi] ${p.slug} ${r.size}: ${r.mattress} -> ${price}`); r.mattress = price; }
      }
      const q = p.size_prices.find((r) => r.size === "Queen");
      if (q) p.price = q.mattress;
    }
    return data;
  });

  // The sale ad that is live on the day the site is built. The browser checks
  // the date again (src/assets/js/site.js), so the ad changes on schedule anyway.
  // Changes every build so browsers fetch fresh CSS and JS after each update
  eleventyConfig.addGlobalData("build", () => Date.now().toString(36));
  eleventyConfig.addGlobalData("sale", () => {
    const { show, ads } = JSON.parse(readFileSync("src/_data/ads.json", "utf8"));
    for (const ad of Object.values(ads)) ad.alt = `${ad.ribbon} at Bed Back & Blinds. ${ad.offers || AD_OFFERS}`;
    const now = adSchedule.BBBAdSchedule.current(new Date());
    return { show, ads, ...ads[now.id], ends: now.ends };
  });

  // The manufacturer promotion a product is in (src/_data/promos.yml), if any. "live" is for the
  // day the site is built. The browser checks the dates again (site.js), so promos switch on schedule.
  const manualPromos = loadYaml(readFileSync("src/_data/promos.yml", "utf8")) || [];
  // Tempur Sealy's national sales from its product data (src/_data/tsi.json), for every product
  // with a `tsi:` name. A sale entered by hand in promos.yml wins for its products and dates
  // (it carries the banner and the offer details page).
  const tsiModels = (() => { try { return JSON.parse(readFileSync("src/_data/tsi.json", "utf8")).models || {}; } catch { return {}; } })();
  const tsiNorm = (s) => s.toLowerCase().split(/\s+/).join(" ").trim();
  const autoPromos = {};
  for (const p of loadYaml(readFileSync("src/_data/products.yml", "utf8")) || []) {
    const m = p.tsi && tsiModels[tsiNorm(p.tsi)];
    for (const [name, pr] of Object.entries((m && m.promos) || {})) {
      const covered = manualPromos.some((mp) => mp.start <= pr.end && pr.start <= mp.end && mp.offers.some((o) => o.products.includes(p.slug)));
      if (covered) continue;
      const key = `${name}|${pr.start}|${pr.end}`;
      const ap = autoPromos[key] ||= { name: name.replace(/\s+20\d\d$/, ""), start: pr.start, end: pr.end, auto: true, offers: [] };
      let o = ap.offers.find((x) => x.off === pr.off);
      if (!o) ap.offers.push(o = { off: pr.off, products: [] });
      o.products.push(p.slug);
    }
  }
  const promos = [...manualPromos, ...Object.values(autoPromos)].sort((a, b) => a.start.localeCompare(b.start));
  // The sale for a product: the one running today, or else the next one coming up.
  const todayStr = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
  const promoFor = (slug) => {
    const t = todayStr();
    for (const pr of promos) {
      if (pr.end < t) continue;
      const offer = pr.offers.find((o) => o.products.includes(slug));
      if (offer) return { pr, offer };
    }
    return null;
  };
  const furnitureSale = JSON.parse(readFileSync("src/_data/furniture_sale.json", "utf8"));
  const localDay = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
  for (const ap of promos.filter((x) => x.auto)) {
    const top = Math.max(...ap.offers.map((o) => o.off));
    const end = localDay(ap.end);
    ap.banner = { title: `${ap.name}: save up to $${top} on select Tempur-Pedic & Sealy mattresses and bases`,
      text: `Through ${end.toLocaleString("en-US", { month: "long" })} ${end.getDate()}. Sale prices are on each bed, and the savings come off in the cart.`,
      link: "/mattresses/", image: "/assets/img/products/tp-tempur-luxeadapt-soft.png" };
  }
  eleventyConfig.addGlobalData("salePromos", promos);
  // Every Malouf size with its SKU and minimum advertised price (scripts/import-malouf-sizes.py).
  const maloufSizes = JSON.parse(readFileSync("src/_data/malouf_sizes.json", "utf8"));
  // The same size-and-option lists for Tempur Sealy items in our catalog (tsi.json "items", refreshed
  // daily) and for products that list their own `variants:` (from a price sheet).
  // `tsi_items: { option_label, prefixes: { "<SKU prefix>": "<option name, or 'color'>" } }`.
  const SIZE_ORDER = ["Twin", "Twin XL", "Full", "Queen", "King", "California King", "Split King", "Split Head King", "Split Queen", "Split California King", "Standard", "One size"];
  const SIZE_NAMES = { "twin xl": "Twin XL", "twin long": "Twin XL", "cal king": "California King", "split cal king": "Split California King",
    "double": "Full", "small": "One size", "medium": "One size", "large": "One size", "": "One size" };
  const COLOR_NAMES = { Gray: "Cool Gray", Blue: "Sleepy Blue", Mist: "Silver Mist", Indigo: "Vintage Indigo" };
  const tsiItems = (() => { try { return JSON.parse(readFileSync("src/_data/tsi.json", "utf8")).items || {}; } catch { return {}; } })();
  for (const p of loadYaml(readFileSync("src/_data/products.yml", "utf8")) || []) {
    let variants = (p.variants || []).map((v) => ({ ...v }));
    if (p.tsi_items) {
      for (const [sku, it] of Object.entries(tsiItems)) {
        const pre = Object.keys(p.tsi_items.prefixes).find((x) => sku.startsWith(x));
        if (!pre || !it.price) continue;
        const raw = it.size.toLowerCase().replace(/\s+/g, " ").trim();
        let size = SIZE_NAMES[raw] || it.size.replace(/\b\w/g, (c) => c.toUpperCase());
        // Split bases and foundations are sold by the half.
        if (/^split/i.test(size) && ["base", "foundation"].includes(p.type) && !/head/i.test(size)) size += " (each half)";
        let option = p.tsi_items.prefixes[pre];
        if (option === "color") option = COLOR_NAMES[it.color] || it.color;
        variants.push({ size, option: option || null, sku, price: it.price });
      }
    }
    if (!variants.length) continue;
    const rank = (s) => { const i = SIZE_ORDER.indexOf(s.replace(" (each half)", "")); return i < 0 ? 99 : i; };
    variants.sort((a, b) => rank(a.size) - rank(b.size) || String(a.option).localeCompare(String(b.option)));
    const options = [...new Set(variants.map((v) => v.option).filter(Boolean))];
    const sizes = [...new Set(variants.map((v) => v.size))];
    const q = variants.findIndex((v) => v.size === "Queen");
    maloufSizes[p.slug] = { label: p.price_label.replace(/^Queen /, "").replace(/^\w/, (c) => c.toUpperCase()),
      ...(options.length > 1 && { option_label: (p.tsi_items && p.tsi_items.option_label) || "Option", options }),
      sizes, min: Math.min(...variants.map((v) => v.price)), default: q < 0 ? 0 : q,
      variants: variants.map((v) => ({ size: v.size, option: options.length > 1 ? v.option : null, sku: v.sku, price: v.price })) };
  }
  eleventyConfig.addFilter("sizes", (p) => maloufSizes[p.slug] || null);

  eleventyConfig.addFilter("promo", (p) => {
    const found = promoFor(p.slug);
    if (found) {
      const { pr: promo, offer } = found;
      const today = new Date(); today.setHours(0, 0, 0, 0);
      const end = localDay(promo.end);
      return {
        name: promo.name, off: offer.off, dates: `${promo.start}|${promo.end}`, details: promo.details,
        ends: `through ${end.toLocaleString("en-US", { month: "long" })} ${end.getDate()}`,
        live: today >= localDay(promo.start) && today <= end,
      };
    }
    return null;
  });

  // Everything the cart can sell, with selling prices and the delivery and tax settings.
  // Built to /cart-catalog.json, which both the cart page and the checkout worker read,
  // so the browser never decides a price. Pillows priced "From" are left out.
  eleventyConfig.addFilter("cartCatalog", (products, furniture, fprices, shop, zips, alta, graber) => {
    const items = {};
    const url = (p) => `/${p.section || "mattresses"}/${p.slug}/`;
    for (const p of products) {
      // Bedding needs a Malouf SKU (or a choice of SKUs) so the order can be placed on the WRC.
      if (p.section === "bedding" && !p.sku && !p.options && !maloufSizes[p.slug]) continue;
      if (p.call_for_price) continue;
      if (p.price_from && !p.options) continue;
      const found = promoFor(p.slug);
      const promo = found && { off: found.offer.off, start: found.pr.start, end: found.pr.end };
      const base = { image: p.images[0], url: url(p), ...(promo && { promo }), ...(p.ship_free && { ship: true }),
        ...(p.brand === "Malouf" && ["pillow", "sheets", "protector", "topper"].includes(p.type) && { ship: "parcel" }) };
      const size = p.price_label.split(" ")[0];
      const sz = maloufSizes[p.slug];
      if (sz) {
        for (const v of sz.variants) {
          items[`p:${p.slug}|${v.sku}`] = { ...base, name: `${p.brand} ${p.name}, ${v.size}${v.option ? `, ${v.option}` : ""} (SKU ${v.sku})`, price: v.price };
        }
      } else if (p.options) {
        for (const c of p.options.choices) {
          items[`p:${p.slug}|${c.sku}`] = { ...base, name: `${p.brand} ${p.name}, ${size}, ${c.name} (SKU ${c.sku})`, price: c.price || p.price };
        }
      } else if (p.sku) {
        items[`p:${p.slug}`] = { ...base, name: `${p.brand} ${p.name} (${p.price_label}, SKU ${p.sku})`, price: p.price };
      } else if (p.size_prices) {
        p.size_prices.forEach((r, i) => {
          items[`p:${p.slug}:${i}`] = { ...base, name: `${p.brand} ${p.name}, ${r.size} mattress`, price: r.mattress };
        });
      } else {
        items[`p:${p.slug}`] = { ...base, name: `${p.brand} ${p.name} (${p.price_label})`, price: p.price };
      }
    }
    // Coaster furniture joins the cart only once Coaster approves online selling (shop.coaster_online).
    for (const f of shop.coaster_online ? furniture.items : []) {
      const fp = fprices[f.sku];
      if (!fp) continue;
      // A sale price works like a promo: the regular price, less the savings between the sale dates.
      const fsale = fp.sale && { off: Math.round((fp.price - fp.sale) * 100) / 100, start: furnitureSale.start, end: furnitureSale.end };
      items[`f:${f.sku}`] = { name: `Coaster ${f.full_name} (item ${f.sku})`, price: fp.price,
        ...(fsale && { promo: fsale }), image: f.image, url: `/furniture/item/${f.slug}/` };
    }
    const { note, checkout_url, coaster_online, alta: altaShop, graber: graberShop, ...settings } = shop;
    // Made-to-measure Alta blinds are priced from Alta's grids (see assets/js/alta-price.js), not listed one by one.
    const altaCat = altaShop && altaShop.online && alta && { products: alta.products.map((p) => ({ ...p, images: undefined, blurb: undefined, depth: undefined, color_note: undefined, materials: p.materials.map(({ swatches, ...m }) => m) })), grids: alta.grids, valance: alta.valance,
      discount: altaShop.discount, ship_first: altaShop.ship_first, ship_each: altaShop.ship_each, base: altaShop.base };
    // Graber works the same way, with "g:" cart ids.
    const graberCat = graberShop && graberShop.online && graber && { products: graber.products.map((p) => ({ ...p, images: undefined, blurb: undefined, depth: undefined, color_note: undefined, materials: p.materials.map(({ swatches, ...m }) => m) })), grids: graber.grids, valance: graber.valance,
      brand: graberShop.brand, prefix: graberShop.prefix, discount: graberShop.discount, ship_first: graberShop.ship_first, ship_each: graberShop.ship_each,
      oversize_w: graberShop.oversize_w, oversize_fee: graberShop.oversize_fee, base: graberShop.base };
    return { ...settings, zips, items, ...(altaCat && { alta: altaCat }), ...(graberCat && { graber: graberCat }) };
  });

  // Google Merchant Center product feed (/google-feed.xml): everything in the cart catalog that
  // ships (Tempur-Pedic and Malouf). Links carry ?v=<cart id> so the page opens on that size and
  // shows the same price as the feed. Pickup-only items and made-to-measure Alta blinds are left out.
  eleventyConfig.addFilter("googleFeed", (cat, products, site, shop, alta, graber) => {
    const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
    const plain = (t) => String(t).replace(/[®™]/g, "").replace(/\s+/g, " ").trim();
    const money = (n) => n.toFixed(2) + " USD";
    const today = new Date().toISOString().slice(0, 10);
    const bySlug = Object.fromEntries(products.map((p) => [p.slug, p]));
    const out = [];
    for (const [id, it] of Object.entries(cat.items)) {
      if (!it.ship || !id.startsWith("p:")) continue;
      const p = bySlug[id.slice(2).split(/[|:]/)[0]];
      if (!p) continue;
      const title = plain(it.name.replace(/ \(.*SKU [A-Za-z0-9-]+\)$/, ""));
      const sku = (id.match(/\|(.+)$/) || [])[1] || p.sku;
      const bedding = p.section === "bedding";
      const shipFee = it.ship === "parcel" && it.price <= shop.parcel.free_over ? shop.parcel.fee : 0;
      const pr = it.promo && it.promo.end >= today ? it.promo : null;
      out.push(`<item>
<g:id>${esc(sku && id.includes("|") ? sku : id.slice(2).replace(/[^A-Za-z0-9_-]/g, "_").slice(0, 50))}</g:id>
<g:title>${esc(title.slice(0, 150))}</g:title>
<g:description>${esc(plain([title + "."].concat(p.features || []).join(" ")).slice(0, 4900))}</g:description>
<g:link>${esc(site.url + it.url + "?v=" + encodeURIComponent(id))}</g:link>
<g:image_link>${esc(site.url + it.image)}</g:image_link>
<g:availability>in_stock</g:availability>
<g:condition>new</g:condition>
<g:price>${money(it.price)}</g:price>${pr ? `
<g:sale_price>${money(it.price - pr.off)}</g:sale_price>
<g:sale_price_effective_date>${pr.start}T00:00-06:00/${pr.end}T23:59-06:00</g:sale_price_effective_date>` : ""}
<g:brand>${esc(plain(p.brand))}</g:brand>${sku ? `
<g:mpn>${esc(sku)}</g:mpn>` : `
<g:identifier_exists>no</g:identifier_exists>`}
<g:google_product_category>${bedding ? "Home &amp; Garden &gt; Linens &amp; Bedding &gt; Bedding" : "Furniture &gt; Beds &amp; Accessories &gt; Mattresses"}</g:google_product_category>
<g:shipping><g:country>US</g:country><g:price>${money(shipFee)}</g:price></g:shipping>
</item>`);
    }
    // Alta and Graber: one example blind per type, at a common size, in a white or neutral color. The link
    // opens the order page filled in with it, so the page shows the same price.
    const blurbs = Object.fromEntries([...((alta && alta.products) || []), ...((graber && graber.products) || [])].map((p) => [p.slug, p.blurb || ""]));
    for (const [mtm, pre, brandName] of [[cat.alta, "a:", "Alta Window Fashions"], [cat.graber, "g:", "Graber"]]) {
      for (const ap of mtm ? mtm.products : []) {
        const wide = /vertical-blinds|sliding-panels/.test(ap.slug);
        const [W, H] = wide ? [72, 84] : [36, 60];
        // The lowest-priced collection that comes in a light neutral color, with each option's first choice that fits.
        let found = null;
        for (const m of ap.materials) {
          const c = m.colors.find((x) => /white|snow|alabaster|ivory|cream|linen|natural|sand|wheat|beige/i.test(x));
          if (!c) continue;
          const opts = ap.options.map((o) => (o.choices.find((ch) => (!ch.only || ch.only.includes(m.id)) && (!ch.min_w || W >= ch.min_w) &&
            (!ch.caps || ch.caps.some((r) => W <= r[0] && H <= r[1])) && (!ch.limit || !((ch.limit.w && W > ch.limit.w) || (ch.limit.h && H > ch.limit.h)))) || o.choices[0]).v);
          const id = [pre + ap.slug, m.id, c, W * 8, H * 8, "inside", ...opts, ""].join("|");
          const item = globalThis.altaItem(mtm, id);
          if (item && (!found || item.price < found.item.price)) found = { id, item, m, c };
        }
        if (!found) continue;
        const { id, item, m, c } = found;
        const short = brandName.split(" ")[0];
        const title = `${short} ${ap.name}, ${m.label}, ${c}, ${W}" x ${H}"`;
        out.push(`<item>
<g:id>${esc(ap.slug)}</g:id>
<g:title>${esc(plain(title).slice(0, 150))}</g:title>
<g:description>${esc(plain(`${blurbs[ap.slug]} Made to measure: the price shown is for a ${W}" x ${H}" inside-mount ${ap.kind} in ${m.label}, ${c}. Enter your own size on our site to see your price. Online orders are final sale.`).slice(0, 4900))}</g:description>
<g:link>${esc(site.url + mtm.base + ap.slug + "/?v=" + encodeURIComponent(id))}</g:link>
<g:image_link>${esc(site.url + ap.image)}</g:image_link>
<g:availability>in_stock</g:availability>
<g:condition>new</g:condition>
<g:price>${money(item.price)}</g:price>
<g:brand>${brandName}</g:brand>
<g:identifier_exists>no</g:identifier_exists>
<g:google_product_category>Home &amp; Garden &gt; Decor &gt; Window Treatments &gt; Window Blinds &amp; Shades</g:google_product_category>
<g:shipping><g:country>US</g:country><g:price>${money(mtm.ship_first)}</g:price></g:shipping>
</item>`);
      }
    }
    return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel>
<title>Bed Back &amp; Blinds</title><link>${site.url}</link><description>Products from Bed Back &amp; Blinds, Dubuque, Iowa</description>
${out.join("\n")}
</channel></rss>`;
  });

  // Furniture sale percent off, rounded down so it never overstates the savings.
  // Whether a { start, end } date range includes the day the site is built (site.js checks again in the browser).
  // "2026-12-01" -> "December 1"
  eleventyConfig.addFilter("monthDay", (s) => { const d = localDay(s); return `${d.toLocaleString("en-US", { month: "long" })} ${d.getDate()}`; });
  eleventyConfig.addFilter("liveNow", (r) => { const t = new Date(); t.setHours(0, 0, 0, 0); return t >= localDay(r.start) && t <= localDay(r.end); });
  eleventyConfig.addFilter("percentOff", (fp) => Math.floor(100 * (1 - fp.sale / fp.price)));
  // Furniture with a sale price in furniture_prices.yml, biggest percent off first.
  eleventyConfig.addFilter("furnitureOnSale", (items, prices) =>
    items.filter((i) => prices[i.sku]?.sale).sort((a, b) => prices[a.sku].sale / prices[a.sku].price - prices[b.sku].sale / prices[b.sku].price));

  eleventyConfig.addPassthroughCopy("src/assets");
  eleventyConfig.addPassthroughCopy({ "src/favicon.png": "favicon.png" });

  // 1599 -> "$1,599"
  eleventyConfig.addFilter("money", (n) => "$" + Number(n).toLocaleString("en-US", { minimumFractionDigits: Number.isInteger(Number(n)) ? 0 : 2, maximumFractionDigits: 2 }));
  eleventyConfig.addFilter("ofType", (products, types) => products.filter((p) => types.includes(p.type)));
  eleventyConfig.addFilter("shipsFree", (products) => products.filter((p) => p.ship_free));
  // Bed in a Box: mattresses that come compressed in a box (the Malouf line).
  // Lowest price first, by the price each card shows ("From" the smallest size for Malouf, else the listed price).
  // Boxed mattresses priced by size (Coaster) show "From" their smallest size, like Malouf.
  const sizeFrom = (p) => (p.boxed && p.size_prices ? Math.min(...p.size_prices.map((r) => r.mattress)) : null);
  eleventyConfig.addFilter("sizeFrom", sizeFrom);
  const cardPrice = (p) => (maloufSizes[p.slug] ? maloufSizes[p.slug].min : sizeFrom(p) || p.price);
  eleventyConfig.addFilter("boxedShip", (products) => products.filter((p) => p.boxed).sort((a, b) => cardPrice(a) - cardPrice(b)));
  eleventyConfig.addFilter("mattressesOnly", (products) => products.filter((p) => p.section !== "bedding"));
  eleventyConfig.addFilter("inCollection", (products, c) => products.filter((p) => p.collection === c));
  // Everything the site search looks through, built to /search-index.json and loaded by /search/.
  // t title, b brand or kind, u address, i photo, p price, f "From" price, k extra words to match.
  eleventyConfig.addFilter("searchIndex", (products, furniture, fprices, pages) => {
    const clean = (x) => String(x || "").replace(/[®™]/g, "");
    const out = [];
    for (const p of products) {
      const sz = maloufSizes[p.slug];
      out.push({ t: p.name, b: clean(p.brand), y: p.type, u: `/${p.section || "mattresses"}/${p.slug}/`, i: p.images && p.images[0],
        p: sz ? sz.min : p.price, f: !!(sz || p.size_prices || p.price_from),
        k: [p.collection, p.type, p.feel, p.section || "mattress", p.sku, p.price_label,
          ...(sz ? sz.sizes : []), ...(sz && sz.options ? sz.options : []), ...(p.size_prices || []).map((r) => r.size)].map(clean).join(" ") });
    }
    for (const f of furniture.items) {
      const fp = fprices[f.sku];
      out.push({ t: f.name, b: "Coaster", y: f.type, u: `/furniture/item/${f.slug}/`, i: f.image, p: fp ? fp.price : null,
        k: [f.full_name, f.type, f.collection, f.cat_title, f.room_title, f.material, (f.color_family || []).join(" "), f.sku, "furniture"].map(clean).join(" ") });
    }
    for (const pg of pages) {
      const u = pg.url;
      if (!u || !pg.data.title || /^\/(furniture\/item|mattresses|bedding)\/./.test(u) || /cart|thanks|404/.test(u)) continue;
      out.push({ t: pg.data.title, b: "Page", u, k: clean(pg.data.description) });
    }
    return out;
  });

  // What one Alta order page needs to price its product: the product and only its own grids.
  // cfg is shop.alta or shop.graber.
  eleventyConfig.addFilter("altaPageData", (ap, alta, cfg) => {
    const codes = [...new Set(ap.materials.map((m) => m.grid))];
    const pick = (o) => Object.fromEntries(codes.filter((c) => o[c]).map((c) => [c, o[c]]));
    return { products: [ap], grids: pick(alta.grids), valance: pick(alta.valance), discount: cfg.discount, base: cfg.base, brand: cfg.brand, prefix: cfg.prefix };
  });

  // The lowest price for an Alta product: its smallest size in its cheapest collection, after the discount.
  eleventyConfig.addFilter("altaFrom", (ap, alta, cfg) =>
    Math.round(Math.min(...ap.materials.map((m) => alta.grids[m.grid].p[0][0])) * (1 - cfg.discount) * 100) / 100);

  eleventyConfig.addFilter("productUrl", (p) => `/${p.section || "mattresses"}/${p.slug}/`);
  eleventyConfig.addFilter("byBrand", (products, brand) => products.filter((p) => p.brand === brand));
  eleventyConfig.addFilter("bySlugs", (products, slugs) => slugs.map((s) => products.find((p) => p.slug === s)).filter(Boolean));
  eleventyConfig.addFilter("related", (products, product, n = 3) =>
    products.filter((p) => p.brand === product.brand && p.slug !== product.slug && (p.section !== "bedding" || p.collection === product.collection)).slice(0, n));
  eleventyConfig.addFilter("containsUrl", (items, url) => items.some((i) => i.url === url));
  eleventyConfig.addFilter("urlencode", (s) => encodeURIComponent(s));
  // Furniture (Coaster catalog, see scripts/import-coaster.py)
  eleventyConfig.addFilter("furnitureIn", (items, room, cat) => items.filter((i) => i.room === room && (!cat || i.cat === cat)));
  eleventyConfig.addFilter("furnitureRoom", (rooms, slug) => rooms.find((r) => r.slug === slug));
  eleventyConfig.addFilter("furnitureNew", (items, n) => {
    const seen = new Set();
    // The newest pieces, one per category so the row has some variety.
    return items.filter((i) => i.new && !seen.has(i.cat) && seen.add(i.cat)).slice(0, n);
  });
  eleventyConfig.addFilter("furnitureRelated", (items, f, n = 4) => {
    const same = items.filter((i) => i.slug !== f.slug && f.collection && i.collection === f.collection);
    const pool = same.length ? same : items.filter((i) => i.slug !== f.slug && i.cat === f.cat && i.room === f.room);
    return pool.slice(0, n);
  });
  eleventyConfig.addFilter("uniqueValues", (items, key) => [...new Set(items.flatMap((i) => [].concat(i[key] ?? [])))].filter(Boolean).sort());
  // Window treatment lines that can be motorized, leaving out the brand's motorization system itself.
  eleventyConfig.addFilter("motorLines", (groups, system) =>
    groups.flatMap((g) => g.lines).filter((l) => l.name !== system && /motor|powerview|bliss|somfy|automat/i.test([l.summary, ...(l.features || [])].join(" "))));
  eleventyConfig.addFilter("findLine", (groups, name) => groups.flatMap((g) => g.lines).find((l) => l.name === name));
  eleventyConfig.addShortcode("year", () => String(new Date().getFullYear()));

  // Links that leave the site open in a new tab.
  eleventyConfig.addTransform("external-links", function (content) {
    if (!(this.page.outputPath || "").endsWith(".html")) return content;
    return content.replace(/<a\b[^>]*\bhref="(https?:\/\/[^"]+)"[^>]*>/g, (tag, url) => {
      if (/^https?:\/\/(www\.)?bedbackandblinds\.com/.test(url) || /\btarget=/.test(tag)) return tag;
      const withRel = /\brel="/.test(tag)
        ? tag.replace(/\brel="([^"]*)"/, (rel, v) => `rel="${/noopener/.test(v) ? v : v + " noopener"}"`)
        : tag.replace(/>$/, ' rel="noopener">');
      return withRel.replace(/>$/, ' target="_blank">');
    });
  });

  return {
    dir: { input: "src", output: "_site", includes: "_includes", data: "_data" },
    markdownTemplateEngine: "njk",
    htmlTemplateEngine: "njk",
  };
}
