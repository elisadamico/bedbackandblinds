// Prices one made-to-measure blind or shade (Alta, or Graber with the "g:" prefix) from its cart id. The cart page, the Alta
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

  function optIndex(p, key) {
    for (var j = 0; j < p.options.length; j++) if (p.options[j].key === key) return j;
    return -1;
  }

  function altaItem(alta, id) {
    if (!alta || typeof id !== "string" || id.slice(0, 2) !== (alta.prefix || "a:")) return null;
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
    // Size limits for one fabric or collection, where they differ from the product's.
    if ((m.min_w && W < m.min_w) || (m.max_w && W > m.max_w) || (m.min_h && H < m.min_h) || (m.max_h && H > m.max_h)) return null;
    if (m.max_sqft && W * H > m.max_sqft * 144) return null;   // largest shade Alta makes in this weave (square feet)
    for (i = 0; i < g.w.length; i++) if (g.w[i] >= W) { wi = i; break; }
    for (i = 0; i < g.h.length; i++) if (g.h[i] >= H) { hi = i; break; }
    if (wi < 0 || hi < 0 || g.p[hi][wi] == null) return null;   // larger than Alta makes it
    var list = g.p[hi][wi], picked = [];
    for (i = 0; i < p.options.length; i++) {
      var o = p.options[i], v = parts[6 + i];
      var c = o.choices.filter(function (x) { return x.v === v; })[0];
      if (!c) return null;
      if (c.only && c.only.indexOf(m.id) < 0) return null;   // choice not made for this fabric/collection
      // "limit": {w, h, unless: {key, v}} — largest size for this choice, unless another option
      // has the given value (e.g. cordless lifts stop at 84" tall, but a motor can go taller).
      // "min_w": narrowest width for this choice; "caps": [[width up to, tallest height], ...], first that fits the width.
      if (c.min_w && W < c.min_w) return null;
      if (c.caps) { var cap = c.caps.filter(function (r) { return W <= r[0]; })[0]; if (!cap || H > cap[1]) return null; }
      var lim = c.limit;
      if (lim && !(lim.unless && parts[6 + optIndex(p, lim.unless.key)] === lim.unless.v) &&
          ((lim.w && W > lim.w) || (lim.h && H > lim.h))) return null;
      // Remote and charger only go with a motor.
      if (o.needs && v !== "n" && parts[6 + optIndex(p, o.needs)] === "n") return null;
      if (typeof c.add === "number") list += c.add;
      else if (c.add && (c.add.motor || c.add.rules)) {
        // A charge by size (motors, some upgrades): the first [width to, height to, $] rule that
        // fits, plus any extra when another option has a given value (e.g. top-down/bottom-up).
        var rule = (c.add.motor || c.add.rules).filter(function (r) { return W <= r[0] && H <= r[1]; })[0];
        if (!rule) return null;   // too big for this option
        list += rule[2];
        if (c.add.with && parts[6 + optIndex(p, c.add.with.key)] === c.add.with.v) list += c.add.with.add;
      }
      else list += alta.valance[m.grid][c.add.split(":")[1]][wi];
      // "allow": {otherKey: [values]} limits what another option may be alongside this choice
      // (e.g. a motor replaces the cordless lift).
      if (c.allow) for (var k in c.allow) if (c.allow[k].indexOf(parts[6 + optIndex(p, k)]) < 0) return null;
      var hush = c.quiet_with && parts[6 + optIndex(p, c.quiet_with.key)] === c.quiet_with.v;
      if (!c.quiet && !hush) picked.push(c.name || c.label.replace(" (included)", ""));   // "name": shorter wording for the order
    }
    var room = clean(parts[6 + p.options.length], 30);
    if (room !== parts[6 + p.options.length]) return null;
    return {
      name: (alta.brand || "Alta") + " " + p.name + ", " + m.label + ", " + (color || "color to confirm") + ", " + inches(w8) + " W x " + inches(h8) + " H, " +
        mount + " mount" + (picked.length ? ", " + picked.join(", ") : "") + (room ? " (" + room + ")" : ""),
      price: Math.round(list * (1 - alta.discount) * 100) / 100,
      list: list,
      w: W,
      image: p.image,
      url: alta.base + p.slug + "/",
      alta: true,   // made to measure (any brand)
      brand: alta.brand || "Alta",
      oversize: !!(alta.oversize_w && W > alta.oversize_w),   // wider than the long-box limit: extra shipping
    };
  }

  root.altaItem = altaItem;
  root.altaInches = inches;
  root.altaClean = clean;
})(typeof globalThis !== "undefined" ? globalThis : this);
