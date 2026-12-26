// Alta order pages: pick a fabric, color, size, and options, see the price, and add the blind to the cart.
// Pricing comes from alta-price.js, the same code the cart page and the checkout worker use.
// It waits for DOMContentLoaded because alta-price.js loads after this file (with the site's other scripts).
document.addEventListener("DOMContentLoaded", function () {
  var box = document.querySelector("[data-alta-order]");
  var dataEl = document.getElementById("alta-data");
  if (!box || !dataEl || !window.altaItem) return;
  var alta = JSON.parse(dataEl.textContent), p = alta.products[0];
  var q = function (s) { return box.querySelector(s); };
  var mat = q("[data-alta-mat]"), colorSel = q("[data-alta-color]"), colorFree = q("[data-alta-color-free]");
  var w = q("[data-alta-w]"), w8 = q("[data-alta-w8]"), h = q("[data-alta-h]"), h8 = q("[data-alta-h8]");
  var room = q("[data-alta-room]"), price = q("[data-alta-price]"), listEl = q("[data-alta-list]") || { hidden: true };
  var range = q("[data-alta-range]"), err = q("[data-alta-error]"), added = q("[data-alta-added]");
  var opts = box.querySelectorAll("[data-alta-opt]");
  function money(n) { return "$" + n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function material() { return p.materials.filter(function (m) { return m.id === mat.value; })[0]; }

  function fillColors() {
    var m = material(), has = m.colors.length;
    q("[data-alta-color-pick]").hidden = !has;
    box.querySelectorAll("[data-alta-color-text]").forEach(function (el) { el.hidden = has; });
    colorSel.innerHTML = '<option value="">Choose a color</option>' + m.colors.map(function (c) { return "<option>" + c + "</option>"; }).join("");
    // Swatch pictures, where we have them: clicking one picks that color in the menu.
    var sw = m.swatches || {};
    swatches.innerHTML = m.colors.filter(function (c) { return sw[c]; }).map(function (c) {
      return '<button type="button" data-color="' + c + '" title="' + c + '" aria-label="' + c + '"><img src="' + sw[c] + '" alt="" width="56" height="56" loading="lazy"><span>' + c + "</span></button>";
    }).join("");
    swatches.hidden = !swatches.children.length;
    markSwatch();
    var g = alta.grids[m.grid];
    range.textContent = "Made up to " + g.w[g.w.length - 1] + '" wide and ' + g.h[g.h.length - 1] + '" tall (the widest sizes are not made in every height). Smallest: ' + p.min_w + '" x ' + p.min_h + '".';
  }
  var swatches = q("[data-alta-swatches]");
  function markSwatch() {
    swatches.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.color === colorSel.value); });
  }
  swatches.addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (!b) return;
    colorSel.value = b.dataset.color;
    colorSel.dispatchEvent(new Event("change", { bubbles: true }));
  });
  colorSel.addEventListener("change", markSwatch);
  function id() {
    var m = material();
    var color = m.colors.length ? colorSel.value : window.altaClean(colorFree.value, 40);
    var mount = box.querySelector("input[type=radio]:checked").value;
    var parts = [p.slug, m.id, color, (parseInt(w.value, 10) || 0) * 8 + +w8.value, (parseInt(h.value, 10) || 0) * 8 + +h8.value, mount];
    opts.forEach(function (s) { parts.push(s.value); });
    parts.push(window.altaClean(room.value, 30));
    return "a:" + parts.join("|");
  }
  // The samples link carries the fabric and color picked so far to the contact form.
  var samples = q("[data-alta-samples]");
  function samplesLink() {
    var m = material(), c = m.colors.length ? colorSel.value : window.altaClean(colorFree.value, 40);
    var what = "Alta " + p.name + ", " + m.label + (c ? ", " + c : "");
    samples.href = "/contact/?samples=" + encodeURIComponent(what) + "#form";
  }
  function update() {
    err.hidden = true; added.hidden = true;
    samplesLink();
    var item = w.value && h.value ? window.altaItem(alta, id()) : null;
    // Price shows as soon as the size fits, even before a color is chosen.
    if (!item && w.value && h.value && material().colors.length && !colorSel.value) {
      var tmp = id().split("|"); tmp[2] = material().colors[0]; item = window.altaItem(alta, tmp.join("|"));
    }
    var tooBigForMotor = false;
    if (!item && motor && motor.value !== "n" && w.value && h.value) {
      var nm = id().split("|"), mi = 6 + p.options.map(function (o) { return o.key; }).indexOf("motor");
      if (!nm[2] && material().colors.length) nm[2] = material().colors[0];
      nm[mi] = "n"; p.options.forEach(function (o, j) { if (o.needs) nm[6 + j] = "n"; });
      tooBigForMotor = !!window.altaItem(alta, nm.join("|"));
    }
    var needs = "";
    if (!item && !tooBigForMotor && w.value && h.value) {
      var base = id().split("|");
      if (!base[2] && material().colors.length) base[2] = material().colors[0];
      p.options.forEach(function (o, j) {
        if (needs || o.needs) return;
        o.choices.forEach(function (c) {
          if (needs || c.v === base[6 + j]) return;
          var t = base.slice(); t[6 + j] = c.v;
          if (window.altaItem(alta, t.join("|"))) needs = c.label;
        });
      });
    }
    if (needs) { price.innerHTML = "<span>For this size, choose " + needs.replace(/ \(included\)/, "") + ".</span>"; listEl.hidden = true; return; }
    if (tooBigForMotor) { price.innerHTML = '<span>Motorized shades go up to 120" wide and 108" tall. For larger windows, book an in-home consultation.</span>'; listEl.hidden = true; return; }
    if (item) { price.textContent = money(item.price); listEl.textContent = money(item.list); listEl.hidden = false; }
    else { price.innerHTML = "<span>" + (w.value && h.value ? "We don't make that size. Check your measurements." : "Enter your size to see the price") + "</span>"; listEl.hidden = true; }
  }
  // Remote and charger show only with a motor; choosing a motor suggests a white remote and the 10 ft charger.
  var motor = q('[data-key="motor"]');
  function motorParts(fresh) {
    if (!motor) return;
    var on = motor.value !== "n";
    box.querySelectorAll("[data-alta-needs]").forEach(function (l) {
      var s = l.querySelector("select");
      l.hidden = !on;
      if (!on) s.value = "n";
      else if (fresh && s.value === "n") s.selectedIndex = 1;
    });
    q("[data-alta-motor-note]").hidden = !on;
  }
  if (motor) motor.addEventListener("change", function () { motorParts(true); fitChoices(); update(); });
  motorParts(false);
  box.addEventListener("input", update);
  box.addEventListener("change", update);
  // Some choices are only made for certain collections (e.g. a valance that comes built in elsewhere).
  // A picked choice may limit another option, e.g. a motor allows only the standard lift.
  function allowed(key, v) {
    var ok = true;
    opts.forEach(function (sel, j) {
      var c = p.options[j].choices[sel.selectedIndex];
      if (c && c.allow && c.allow[key] && c.allow[key].indexOf(v) < 0) ok = false;
    });
    return ok;
  }
  function fitChoices() {
    var m = material();
    opts.forEach(function (sel, j) {
      var o = p.options[j];
      o.choices.forEach(function (c, k) {
        var ok = (!c.only || c.only.indexOf(m.id) >= 0) && allowed(o.key, c.v);
        sel.options[k].hidden = sel.options[k].disabled = !ok;
        if (!ok && sel.selectedIndex === k) sel.selectedIndex = 0;
      });
      var label = sel.closest("label");
      if (!label.hasAttribute("data-alta-needs")) label.hidden = o.choices.filter(function (c) { return (!c.only || c.only.indexOf(m.id) >= 0) && allowed(o.key, c.v); }).length < 2;
    });
  }
  mat.addEventListener("change", function () { fillColors(); fitChoices(); update(); });

  q("[data-alta-add]").addEventListener("click", function () {
    var m = material(), problem = "";
    if (m.colors.length && !colorSel.value) problem = "Please choose a color.";
    else if (!m.colors.length && !window.altaClean(colorFree.value, 40)) problem = "Please enter a color from Alta's sample book.";
    else if (!w.value || !h.value) problem = "Please enter the width and height.";
    var key = id(), item = !problem && window.altaItem(alta, key);
    if (!problem && !item) problem = "We can't make that size in this " + (p.material_label || "fabric").toLowerCase() + ". Check the measurements and this fabric's size limits.";
    if (problem) { err.textContent = problem; err.hidden = false; return; }
    var cart; try { cart = JSON.parse(localStorage.getItem("bbb-cart")) || []; } catch (e) { cart = []; }
    var line = cart.filter(function (i) { return i.id === key; })[0];
    if (line) line.qty++; else cart.push({ id: key, qty: 1 });
    try { localStorage.setItem("bbb-cart", JSON.stringify(cart)); } catch (e) {}
    var n = cart.reduce(function (s, i) { return s + i.qty; }, 0);
    document.querySelectorAll("[data-cart-count]").forEach(function (el) { el.textContent = n; el.hidden = !n; });
    added.hidden = false;
  });

  // A link with ?v=<cart id> (from Google Shopping) opens the page filled in with that blind.
  var pre = new URLSearchParams(location.search).get("v");
  var pp = pre && pre.indexOf("a:" + p.slug + "|") === 0 ? pre.slice(2).split("|") : null;
  if (pp && pp.length === 7 + p.options.length && p.materials.some(function (m) { return m.id === pp[1]; })) {
    mat.value = pp[1];
    fillColors();
    if (material().colors.length) colorSel.value = pp[2]; else colorFree.value = pp[2];
    w.value = Math.floor(pp[3] / 8); w8.value = pp[3] % 8;
    h.value = Math.floor(pp[4] / 8); h8.value = pp[4] % 8;
    var r = box.querySelector('input[type=radio][value="' + pp[5] + '"]'); if (r) r.checked = true;
    opts.forEach(function (sel, j) { sel.value = pp[6 + j]; });
    motorParts(false);
    room.value = pp[6 + p.options.length];
    markSwatch();
  } else {
    fillColors();
  }
  fitChoices();
  update();
});
