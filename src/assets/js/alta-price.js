// Prices one made-to-measure Alta blind or shade from its cart id. The cart page, the Alta
// order pages, and the checkout worker all use this same file, so they always agree.
//
// A cart id looks like  a:alta-honeycomb-shades|H52|Farina|276|480|inside|cl|Kitchen
// (product | fabric or collection | color | width in eighths of an inch | height in eighths |
//  mount | one value per product option | room name). Prices come from Alta's grids:
// the smallest "width to" and "height to" sizes that fit, plus option charges, less alta.discount.
(function (root) {
  function clean(s, n) { return String(s || "").replace(/[|<>"\\]/g, "").replace(/\s+/g, " ").trim().slice(0, n); }
  function inches(e) {
    var whole = Math.floor(e / 8), r = e % 8, g = r && (r % 4 === 0 ? 4 : r % 2 === 0 ? 2 : 1);
    return (whole ? whole : "") + (r ? (whole ? " " : "") + (r / g) + "/" + (8 / g) : "") + '"';
  }

  function altaItem(alta, id) {
    if (!alta || typeof id !== "string" || id.slice(0, 2) !== "a:") return null;
    var parts = id.slice(2).split("|");
    var p = alta.products.filter(function (x) { return x.slug === parts[0]; })[0];
    if (!p || parts.length !== 7 + p.options.length) return null;
    var m = p.materials.filter(function (x) { return x.id === parts[1]; })[0];
    if (!m) return null;
    var color = clean(parts[2], 40);
    if (color !== parts[2] || (m.colors.length && m.colors.indexOf(color) < 0)) return null;
    var w8 = Number(parts[3]), h8 = Number(parts[4]), mount = parts[5];
    if (!(w8 % 1 === 0 && h8 % 1 === 0) || (mount !== "inside" && mount !== "outside")) return null;
    if (w8 < p.min_w * 8 || h8 < p.min_h * 8) return null;
    var g = alta.grids[m.grid], W = w8 / 8, H = h8 / 8, wi = -1, hi = -1, i;
    for (i = 0; i < g.w.length; i++) if (g.w[i] >= W) { wi = i; break; }
    for (i = 0; i < g.h.length; i++) if (g.h[i] >= H) { hi = i; break; }
    if (wi < 0 || hi < 0 || g.p[hi][wi] == null) return null;   // larger than Alta makes it
    var list = g.p[hi][wi], picked = [];
    for (i = 0; i < p.options.length; i++) {
      var o = p.options[i], v = parts[6 + i];
      var c = o.choices.filter(function (x) { return x.v === v; })[0];
      if (!c) return null;
      if (typeof c.add === "number") list += c.add;
      else list += alta.valance[m.grid][c.add.split(":")[1]][wi];
      picked.push(c.label.replace(" (included)", ""));
    }
    var room = clean(parts[6 + p.options.length], 30);
    if (room !== parts[6 + p.options.length]) return null;
    return {
      name: "Alta " + p.name + ", " + m.label + ", " + (color || "color to confirm") + ", " + inches(w8) + " W x " + inches(h8) + " H, " +
        mount + " mount, " + picked.join(", ") + (room ? " (" + room + ")" : ""),
      price: Math.round(list * (1 - alta.discount) * 100) / 100,
      list: list,
      w: W,
      image: p.image,
      url: alta.base + p.slug + "/",
      alta: true,
    };
  }

  // Installation for one blind: small up to install.up_to_width inches wide, large above (plus motorized, when offered).
  function altaInstall(alta, item) {
    var f = alta.install;
    return (item.w <= f.up_to_width ? f.small : f.large) + (item.motor ? f.motorized : 0);
  }

  root.altaItem = altaItem;
  root.altaInstall = altaInstall;
  root.altaInches = inches;
  root.altaClean = clean;
})(typeof globalThis !== "undefined" ? globalThis : this);
