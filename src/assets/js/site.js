// Menu, dropdowns, product filters, product photo switcher, and the gallery viewer.
(function () {
  // --- Menu and dropdowns ---
  var nav = document.querySelector(".site-header");
  var menuToggle = document.querySelector(".nav-toggle");
  var subToggles = document.querySelectorAll(".sub-toggle");
  function closeSubs(except) { subToggles.forEach(function (b) { if (b !== except) { b.setAttribute("aria-expanded", "false"); b.closest(".has-sub").classList.remove("sub-open"); } }); }
  if (menuToggle) menuToggle.addEventListener("click", function () {
    var open = menuToggle.getAttribute("aria-expanded") === "true";
    menuToggle.setAttribute("aria-expanded", String(!open));
    nav.classList.toggle("is-open", !open);
  });
  subToggles.forEach(function (b) {
    b.addEventListener("click", function () {
      var open = b.getAttribute("aria-expanded") === "true";
      closeSubs(b); b.setAttribute("aria-expanded", String(!open));
      b.closest(".has-sub").classList.toggle("sub-open", !open);
    });
  });
  document.addEventListener("click", function (e) { if (nav && !nav.contains(e.target)) closeSubs(null); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") { closeSubs(null); closeViewer(); } });

  // --- Product filters and sorting (Mattresses page: the brand chips and sort apply to every grid) ---
  var grids = Array.prototype.slice.call(document.querySelectorAll("[data-product-grid]"));
  if (grids.length) {
    var chips = document.querySelectorAll("[data-filter]");
    var sort = document.querySelector("[data-sort]");
    var counts = document.querySelectorAll("[data-count]");
    var lists = grids.map(function (g) { return Array.prototype.slice.call(g.querySelectorAll(".product-card")); });
    function apply() {
      var active = document.querySelector("[data-filter][aria-pressed='true']");
      var f = active ? active.getAttribute("data-filter") : "all";
      var how = sort ? sort.value : "featured";
      grids.forEach(function (grid, i) {
        var shown = 0;
        lists[i].forEach(function (c) {
          var ok = f === "all" || c.dataset.brand === f || c.dataset.type === f;
          c.hidden = !ok; if (ok) shown++;
        });
        var sorted = lists[i].slice();
        if (how === "low") sorted.sort(function (a, b) { return a.dataset.price - b.dataset.price; });
        if (how === "high") sorted.sort(function (a, b) { return b.dataset.price - a.dataset.price; });
        sorted.forEach(function (c) { grid.appendChild(c); });
        if (counts[i]) counts[i].textContent = shown + (shown === 1 ? " product" : " products");
      });
    }
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        chips.forEach(function (c) { c.setAttribute("aria-pressed", "false"); });
        chip.setAttribute("aria-pressed", "true"); apply();
      });
    });
    if (sort) sort.addEventListener("change", apply);
    // A menu link like /mattresses/?brand=Malouf starts on that brand.
    var want = new URLSearchParams(location.search).get("brand");
    chips.forEach(function (c) { if (want && c.textContent.trim() === want) { chips.forEach(function (o) { o.setAttribute("aria-pressed", "false"); }); c.setAttribute("aria-pressed", "true"); } });
    apply();
  }

  // --- Furniture filters (type chips, color, material) ---
  var fGrid = document.querySelector("[data-furniture-grid]");
  if (fGrid) {
    var fCards = Array.prototype.slice.call(fGrid.querySelectorAll(".product-card"));
    var fChips = document.querySelectorAll("[data-group-chip]");
    var fColor = document.querySelector("[data-color]");
    var fMaterial = document.querySelector("[data-material]");
    var fCount = document.querySelector("[data-count]");
    var fEmpty = document.querySelector("[data-empty]");
    function applyFurniture() {
      var active = document.querySelector("[data-group-chip][aria-pressed='true']");
      var g = active ? active.getAttribute("data-group-chip") : "all";
      var shown = 0;
      fCards.forEach(function (c) {
        var ok = (g === "all" || c.dataset.group === g) &&
          (!fColor.value || c.dataset.colors.indexOf("|" + fColor.value + "|") > -1) &&
          (!fMaterial.value || c.dataset.material === fMaterial.value);
        c.hidden = !ok; if (ok) shown++;
      });
      fCount.textContent = shown + (shown === 1 ? " piece" : " pieces");
      fEmpty.hidden = shown > 0;
    }
    fChips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        fChips.forEach(function (c) { c.setAttribute("aria-pressed", "false"); });
        chip.setAttribute("aria-pressed", "true"); applyFurniture();
      });
    });
    fColor.addEventListener("change", applyFurniture);
    fMaterial.addEventListener("change", applyFurniture);
  }

  // --- Product photo switcher ---
  var main = document.querySelector("[data-main-photo]");
  document.querySelectorAll("[data-thumb]").forEach(function (t) {
    t.addEventListener("click", function () {
      main.src = t.getAttribute("data-thumb");
      document.querySelectorAll("[data-thumb]").forEach(function (o) { o.setAttribute("aria-current", "false"); });
      t.setAttribute("aria-current", "true");
    });
  });

  // --- Sale ad: show the one scheduled for today, even if the site was built earlier ---
  var adData = document.getElementById("ad-data");
  var live = adData && window.BBBAdSchedule && window.BBBAdSchedule.current(new Date());
  var ad = live && JSON.parse(adData.textContent)[live.id];
  if (ad) {
    var adImg = document.querySelector("[data-sale-img]");
    if (adImg && adImg.getAttribute("src") !== ad.image) { adImg.src = ad.image; adImg.alt = ad.alt; }
    document.querySelectorAll("[data-sale-ribbon]").forEach(function (el) { el.textContent = ad.ribbon; });
    document.querySelectorAll("[data-sale-ends]").forEach(function (el) { el.textContent = live.ends; });
  }

  // --- Manufacturer promotions (src/_data/promos.yml): show each one only between its dates ---
  function localDay(s) { var p = s.split("-"); return new Date(+p[0], p[1] - 1, +p[2]); }
  var today = new Date(); today.setHours(0, 0, 0, 0);
  document.querySelectorAll("[data-promo]").forEach(function (el) {
    var d = el.getAttribute("data-promo").split("|");
    el.classList.toggle("promo-live", today >= localDay(d[0]) && today <= localDay(d[1]));
  });

  // --- Sliders (swipe on phones, arrow buttons when the cards don't all fit) ---
  document.querySelectorAll("[data-slider]").forEach(function (slider) {
    var track = slider.querySelector("[data-slider-track]");
    var prev = slider.querySelector("[data-slide='-1']"), next = slider.querySelector("[data-slide='1']");
    function update() {
      var max = track.scrollWidth - track.clientWidth - 2;
      prev.hidden = next.hidden = max <= 0;
      prev.disabled = track.scrollLeft <= 2;
      next.disabled = track.scrollLeft >= max;
    }
    [prev, next].forEach(function (b) {
      b.addEventListener("click", function () {
        var slide = track.querySelector(".slide");
        track.scrollBy({ left: +b.getAttribute("data-slide") * (slide ? slide.offsetWidth + 16 : track.clientWidth), behavior: "smooth" });
      });
    });
    track.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  });

  // --- Contact form: fill in the product someone asked about ---
  var about = new URLSearchParams(location.search).get("about");
  var msg = document.querySelector("[data-message]");
  var params = new URLSearchParams(location.search);
  if (params.get("samples") && msg && !msg.value) {
    // Sample requests from the Alta order pages go to Donna.
    msg.value = "Hi Donna, I'd like samples of " + params.get("samples") + ".\nPlease send them to:\n\n";
    var topic = document.querySelector('select[name="Interested in"]');
    if (topic) topic.value = "Alta samples (for Donna)";
  } else if (about && msg && !msg.value) msg.value = "Hi, I have a question about the " + about + ".\n\n";

  // --- Gallery viewer ---
  var viewer = document.querySelector("[data-viewer]");
  var viewerImg = viewer && viewer.querySelector("img");
  var photos = Array.prototype.slice.call(document.querySelectorAll("[data-photo]"));
  var current = -1;
  function show(i) {
    current = (i + photos.length) % photos.length;
    viewerImg.src = photos[current].getAttribute("href");
    viewerImg.alt = photos[current].querySelector("img").alt;
    viewer.hidden = false; document.body.style.overflow = "hidden";
  }
  function closeViewer() { if (viewer && !viewer.hidden) { viewer.hidden = true; document.body.style.overflow = ""; } }
  photos.forEach(function (a, i) { a.addEventListener("click", function (e) { e.preventDefault(); show(i); }); });
  if (viewer) {
    viewer.querySelector("[data-close]").addEventListener("click", closeViewer);
    viewer.querySelector("[data-prev]").addEventListener("click", function () { show(current - 1); });
    viewer.querySelector("[data-next]").addEventListener("click", function () { show(current + 1); });
    viewer.addEventListener("click", function (e) { if (e.target === viewer) closeViewer(); });
    document.addEventListener("keydown", function (e) {
      if (viewer.hidden) return;
      if (e.key === "ArrowLeft") show(current - 1);
      if (e.key === "ArrowRight") show(current + 1);
    });
  }
})();

// Featured product photo carousel (brand pages)
document.querySelectorAll(".spotlight-media").forEach(function (box) {
  var slides = box.querySelectorAll(".spotlight-slide");
  var dots = box.querySelectorAll(".spotlight-dots span");
  var i = 0;
  function show(n) {
    i = (n + slides.length) % slides.length;
    slides.forEach(function (s, k) { s.classList.toggle("is-active", k === i); });
    dots.forEach(function (d, k) { d.classList.toggle("is-active", k === i); });
  }
  box.querySelector(".prev").addEventListener("click", function () { show(i - 1); });
  box.querySelector(".next").addEventListener("click", function () { show(i + 1); });
  var x0 = null;
  box.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
  box.addEventListener("touchend", function (e) {
    if (x0 === null) return;
    var dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 40) show(dx < 0 ? i + 1 : i - 1);
    x0 = null;
  });
});

// Malouf size and color pickers: show the price of the chosen size and set the SKU the cart adds.
document.querySelectorAll("[data-size-pick]").forEach(function (pick) {
  var variants = JSON.parse(pick.getAttribute("data-variants"));
  var slug = pick.getAttribute("data-slug");
  var box = pick.closest(".buy-box");
  var sizeSel = pick.querySelector("[data-pick-size]");
  var optSel = pick.querySelector("[data-pick-option]");
  function find(size, opt) { return variants.filter(function (v) { return v.size === size && (!optSel || v.option === opt); })[0]; }
  function update() {
    if (optSel) {
      // Some colors come in only some sizes: grey those out and move off one that is gone.
      Array.prototype.forEach.call(optSel.options, function (o) { o.disabled = !find(sizeSel.value, o.value); });
      if (optSel.selectedOptions[0].disabled) {
        var ok = Array.prototype.filter.call(optSel.options, function (o) { return !o.disabled; })[0];
        if (ok) optSel.value = ok.value;
      }
    }
    var v = find(sizeSel.value, optSel && optSel.value);
    if (!v) return;
    box.querySelector("[data-size-price]").textContent = "$" + v.price.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    box.querySelector("[data-size-label]").textContent = v.size + (v.option ? ", " + v.option : "");
    var input = box.querySelector("[data-cart-size]");
    if (input) input.value = "p:" + slug + "|" + v.sku;
    var added = box.querySelector("[data-cart-added]");
    if (added) added.hidden = true;
  }
  sizeSel.addEventListener("change", update);
  if (optSel) optSel.addEventListener("change", update);
  update();
});

// Mattress size menus (size_prices): show the chosen size's price, with any sale savings.
document.querySelectorAll("[data-size-prices]").forEach(function (sel) {
  var box = sel.closest(".buy-box");
  var off = +sel.getAttribute("data-off") || 0;
  function money(n) { return "$" + n.toLocaleString("en-US", { minimumFractionDigits: Number.isInteger(n) ? 0 : 2, maximumFractionDigits: 2 }); }
  function set(attr, text) { var el = box.querySelector("[" + attr + "]"); if (el) el.textContent = text; }
  function update() {
    var o = sel.selectedOptions[0], price = +o.getAttribute("data-price");
    set("data-sp-reg", money(price));
    set("data-sp-was", money(price));
    set("data-sp-now", money(price - off));
    set("data-sp-label", o.textContent + " mattress");
    var added = box.querySelector("[data-cart-added]");
    if (added) added.hidden = true;
  }
  sel.addEventListener("change", update);
  update();
});


// Links from Google Shopping carry ?v=<cart id>: open the page on that size or SKU so the price matches.
(function () {
  var v = new URLSearchParams(location.search).get("v");
  if (!v) return;
  var pick = document.querySelector("[data-size-pick]");
  if (pick) {
    var sku = v.split("|")[1];
    var hit = JSON.parse(pick.getAttribute("data-variants")).filter(function (x) { return x.sku === sku; })[0];
    if (hit) {
      var s = pick.querySelector("[data-pick-size]"), o = pick.querySelector("[data-pick-option]");
      s.value = hit.size; if (o) o.value = hit.option;
      s.dispatchEvent(new Event("change"));
      if (o) o.dispatchEvent(new Event("change"));
    }
    return;
  }
  document.querySelectorAll("select[data-cart-size]").forEach(function (sel) {
    if (Array.prototype.some.call(sel.options, function (o) { return o.value === v; })) {
      sel.value = v;
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    }
  });
})();
