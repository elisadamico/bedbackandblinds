// Online ordering: the cart, the header cart count, and the cart page.
// The cart lives in this browser only (localStorage). Prices come from /cart-catalog.json,
// and the checkout worker works the totals out again from the same file, so what
// the cart page shows is what Stripe charges.
(function () {
  var KEY = "bbb-cart";
  var checkoutUrl = document.documentElement.getAttribute("data-checkout");

  function load() { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } }
  function save(cart) { try { localStorage.setItem(KEY, JSON.stringify(cart)); } catch (e) {} showCount(cart); }
  function showCount(cart) {
    var n = cart.reduce(function (s, i) { return s + i.qty; }, 0);
    document.querySelectorAll("[data-cart-count]").forEach(function (el) { el.textContent = n; el.hidden = !n; });
  }
  function money(n) { return "$" + n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }

  // Today's date in Dubuque, as "2026-10-29", for promo start and end dates.
  function today() { return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Chicago" }).format(new Date()); }
  function priceOf(item) {
    var p = item.promo, d = today();
    return p && d >= p.start && d <= p.end ? item.price - p.off : item.price;
  }

  // Meta Pixel events (the Pixel itself loads in base.njk; without it these do nothing).
  // Meta Pixel and the Google tag (each only if it's set up in site.json).
  var GOOGLE = { AddToCart: "add_to_cart", InitiateCheckout: "begin_checkout", Purchase: "purchase" };
  function track(name, data) {
    if (window.fbq) window.fbq("track", name, data);
    if (window.gtag && GOOGLE[name]) {
      window.gtag("event", GOOGLE[name], data.value ? { value: data.value, currency: "USD" } : {});
      // A Google Ads purchase conversion, once the conversion is created in Google Ads.
      if (name === "Purchase" && window.bbbAdsPurchase) window.gtag("event", "conversion", { send_to: window.bbbAdsPurchase, value: data.value, currency: "USD" });
    }
  }
  var PENDING = "bbb-pending-order";

  // The thanks page after a paid checkout reports the purchase once, then empties the cart.
  if (document.querySelector("[data-cart-clear]")) {
    try {
      var pending = JSON.parse(localStorage.getItem(PENDING));
      if (pending && pending.value) track("Purchase", { value: pending.value, currency: "USD" });
      localStorage.removeItem(PENDING);
    } catch (e) {}
    save([]);
  }
  showCount(load());

  // --- Add to cart buttons ---
  document.querySelectorAll("[data-cart-add]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var box = btn.closest(".buy-box") || btn.closest("form, div");
      var size = box.querySelector("[data-cart-size]");
      // On a listing card, the first click opens the size menu; the item is added once a size is chosen.
      var pick = box.querySelector("[data-card-pick]");
      if (pick && pick.hidden) {
        pick.hidden = false;
        btn.textContent = "Add";
        (pick.querySelector("select") || {}).focus && pick.querySelector("select").focus();
        return;
      }
      if (size && !size.value) {
        var msg = box.querySelector("[data-pick-msg]");
        var first = pick && [].filter.call(pick.querySelectorAll("select"), function (s) { return !s.value; })[0];
        if (msg) { msg.textContent = "Please choose " + (first ? first.options[0].text.replace(/^Choose /, "") : "a size") + " first."; msg.hidden = false; }
        if (first) first.focus();
        return;
      }
      var id = size ? size.value : btn.getAttribute("data-cart-add");
      var cart = load();
      var line = cart.filter(function (i) { return i.id === id; })[0];
      if (line) line.qty++; else cart.push({ id: id, qty: 1 });
      save(cart);
      track("AddToCart", { content_ids: [id], content_type: "product" });
      var done = btn.parentNode.querySelector("[data-cart-added]");
      if (done) done.hidden = false;
    });
  });

  // --- Card pickers with a size and an option (Malouf colors): match the pair to a SKU ---
  document.querySelectorAll("[data-card-pick]").forEach(function (pick) {
    var hidden = pick.querySelector("[data-variants]");
    var msg = pick.querySelector("[data-pick-msg]");
    pick.querySelectorAll("select").forEach(function (sel) {
      sel.addEventListener("change", function () { if (msg) msg.hidden = true; });
    });
    if (!hidden) return;
    var vs = JSON.parse(hidden.getAttribute("data-variants"));
    var sSel = pick.querySelector("[data-pick-size]"), oSel = pick.querySelector("[data-pick-opt]");
    function sync() {
      [].forEach.call(oSel.options, function (o) {
        if (!o.value) return;
        o.disabled = !!sSel.value && !vs.some(function (v) { return v.s === sSel.value && v.o === o.value; });
      });
      if (oSel.selectedOptions[0] && oSel.selectedOptions[0].disabled) oSel.value = "";
      var v = vs.filter(function (v) { return v.s === sSel.value && v.o === oSel.value; })[0];
      hidden.value = v ? v.id : "";
    }
    sSel.addEventListener("change", sync);
    oSel.addEventListener("change", sync);
  });

  // --- Cart page ---
  var page = document.querySelector("[data-cart-page]");
  if (!page) return;
  var list = page.querySelector("[data-cart-lines]");
  var empty = page.querySelector("[data-cart-empty]");
  var order = page.querySelector("[data-cart-order]");
  var zipInput = page.querySelector("[data-zip]");
  var zipNote = page.querySelector("[data-zip-note]");
  var totals = page.querySelector("[data-totals]");
  var payBtn = page.querySelector("[data-pay]");
  var error = page.querySelector("[data-pay-error]");
  var catalog, orderTotal = 0;

  var shipOption = page.querySelector("[data-ship-option]"), deliveryOption = page.querySelector("[data-delivery-option]"), pickupOption = page.querySelector("[data-pickup-option]");
  function method() { var r = page.querySelector("[name=method]:checked"); return r ? r.value : "pickup"; }
  // UPS shipping goes to the lower 48 states only (no Alaska, Hawaii, territories, or military ZIPs).
  function lower48(zip) {
    var p = +zip.slice(0, 3);
    return /^\d{5}$/.test(zip) && !((p >= 6 && p <= 9) || (p >= 90 && p <= 98) || p === 340 || (p >= 962 && p <= 969) || p >= 995);
  }
  function iowa(zip) { var p = +zip.slice(0, 3); return p >= 500 && p <= 528; }
  function delivery(zip) {
    var miles = catalog.zips[zip];
    if (miles == null) return null;
    for (var i = 0; i < catalog.delivery.length; i++) if (miles <= catalog.delivery[i].max_miles) return catalog.delivery[i];
    return null;
  }

  // Made-to-measure Alta ("a:") and Graber ("g:") blinds aren't listed in the catalog; alta-price.js prices them from the grids.
  function itemOf(id) {
    var k = id.slice(0, 2), cat = k === "a:" ? catalog.alta : k === "g:" ? catalog.graber : null;
    return cat || k === "a:" || k === "g:" ? (window.altaItem ? window.altaItem(cat, id) : null) : catalog.items[id];
  }

  function render() {
    // Drop anything that is no longer for sale on the site.
    var cart = load().filter(function (i) { return itemOf(i.id); });
    save(cart);
    empty.hidden = cart.length > 0;
    order.hidden = cart.length === 0;
    list.innerHTML = "";
    var subtotal = 0, parcel = 0, blinds = 0, oversize = 0;
    cart.forEach(function (line) {
      var item = itemOf(line.id), each = priceOf(item);
      subtotal += each * line.qty;
      if (item.alta) blinds += line.qty;
      if (item.oversize) oversize += line.qty;
      if (item.ship === "parcel") parcel += each * line.qty;
      var row = document.createElement("div");
      row.className = "cart-line";
      row.innerHTML = '<a class="cart-thumb" href="' + item.url + '"><img alt="" src="' + item.image + '"></a>' +
        '<div class="cart-name"><a href="' + item.url + '"></a><span class="cart-each">' + money(each) + ' each</span></div>' +
        '<label class="cart-qty">Qty <input type="number" min="1" max="20" value="' + line.qty + '"></label>' +
        '<span class="cart-sum">' + money(each * line.qty) + '</span>' +
        '<button type="button" class="cart-remove" aria-label="Remove">Remove</button>';
      row.querySelector(".cart-name a").textContent = item.name;
      row.querySelector("input").addEventListener("change", function (e) {
        line.qty = Math.max(1, Math.min(20, parseInt(e.target.value, 10) || 1)); save(cart); render();
      });
      row.querySelector(".cart-remove").addEventListener("click", function () {
        cart.splice(cart.indexOf(line), 1); save(cart); render();
      });
      list.appendChild(row);
    });

    // UPS shipping is offered only when everything in the cart can ship. Tempur-Pedic and Bed in a Box ship free;
    // Malouf bedding ships free once it reaches parcel.free_over, and costs parcel.fee below that.
    // Compare in cents so a $99.99 item reaches a 99.99 threshold despite floating-point sums.
    var shipFee = parcel > 0 && Math.round(parcel * 100) < Math.round(catalog.parcel.free_over * 100) ? catalog.parcel.fee : 0;
    var canShip = cart.length > 0 && cart.every(function (i) { var it = itemOf(i.id); return it.ship || it.alta; });
    // Blinds ship from Alta or Graber: ship_first for the first blind in the order, then ship_each for
    // each one after, plus an oversize fee for each Graber blind wider than its long-box limit.
    var mtm = catalog.alta || catalog.graber;
    var altaShip = mtm && blinds ? mtm.ship_first + (blinds - 1) * mtm.ship_each + (oversize && catalog.graber ? oversize * catalog.graber.oversize_fee : 0) : 0;
    shipOption.hidden = !canShip;
    // An order of only blinds ships from Alta (no pickup or local delivery). With furniture or a
    // mattress in the order, the blinds come along with that pickup or delivery at no extra charge.
    var onlyBlinds = cart.length > 0 && blinds > 0 && cart.every(function (i) { return itemOf(i.id).alta; });
    deliveryOption.hidden = pickupOption.hidden = onlyBlinds;
    // Shipping and delivery notes: only the ones that apply to what is in the cart.
    var has = { alta: blinds > 0, parcel: parcel > 0,
      tempur: cart.some(function (i) { var it = itemOf(i.id); return it.ship === true && it.name.indexOf("Tempur") === 0; }),
      "malouf-mattress": cart.some(function (i) { var it = itemOf(i.id); return it.ship === true && it.name.indexOf("Malouf") === 0; }) };
    page.querySelectorAll("[data-note]").forEach(function (el) { el.hidden = !has[el.getAttribute("data-note")]; });
    if (onlyBlinds) page.querySelector("[name=method][value=ship]").checked = true;
    // Assembly is offered for furniture, mattresses, bases, and frames (not bedding that ships by UPS, or blinds).
    var canAssemble = cart.some(function (i) { var it = itemOf(i.id); return i.id.slice(0, 2) === "f:" || (i.id.slice(0, 2) === "p:" && it.ship !== "parcel"); });
    assemblyRow.hidden = !canAssemble;
    if (!canAssemble) assembly.checked = false;
    if (!canShip && method() === "ship") page.querySelector("[name=method][value=pickup]").checked = true;

    var m = method(), zip = zipInput.value.trim(), d = null, ok = m === "pickup";
    page.querySelector("[data-zip-row]").hidden = m === "pickup";
    zipNote.textContent = "";
    if (m === "delivery" && zip.length === 5) {
      d = delivery(zip); ok = !!d;
      zipNote.textContent = d ? d.label + ": " + money(d.fee) : "Sorry, we only deliver within 45 miles of our Dubuque store. You can choose store pickup instead.";
    }
    if (m === "ship" && zip.length === 5) {
      ok = lower48(zip);
      zipNote.textContent = ok ? (altaShip && !shipFee ? "Shipping is " + money(altaShip) + "." : shipFee ? "Shipping is " + money(shipFee) + ". Add " + money((Math.round(catalog.parcel.free_over * 100) - Math.round(parcel * 100)) / 100) + " more " + catalog.parcel.label + " for free shipping." + (altaShip ? " Alta shipping is " + money(altaShip) + "." : "") : "Ships free.") : "Sorry, we only ship to the lower 48 states.";
    }
    // Pickup is taxed at the store's rate. Delivered and shipped orders are taxed by Stripe Tax at checkout,
    // from the full address (none outside Iowa), so the cart can only say it will be added.
    var tax = m === "pickup" ? Math.round(subtotal * catalog.tax_rate * 100) / 100 : 0;
    var taxRow = m === "pickup" ? [catalog.tax_label, money(tax)] : m === "ship" && zip.length === 5 && !iowa(zip) ? ["Sales tax", "None outside Iowa"] : ["Sales tax", "Added at checkout"];
    var fee = m === "delivery" && d ? d.fee : m === "ship" ? shipFee + altaShip : 0;
    var feeRow = m === "pickup" ? ["Store pickup", "Free"] : m === "ship" ? [blinds ? "Shipping and handling" : "Shipping", shipFee + altaShip ? money(shipFee + altaShip) : "Free"] : ["Delivery", d ? money(d.fee) : "Enter your ZIP code"];
    var rows = [["Subtotal", money(subtotal)], feeRow];
    totals.innerHTML = "";
    orderTotal = Math.round((subtotal + fee + tax) * 100) / 100;
    rows.concat([taxRow, [m === "pickup" || taxRow[1] !== "Added at checkout" ? "Total" : "Total before tax", money(subtotal + fee + tax)]])
      .forEach(function (r) {
        var row = document.createElement("div");
        row.innerHTML = "<span></span><span></span>";
        row.firstChild.textContent = r[0];
        row.lastChild.textContent = r[1];
        if (r[0].indexOf("Total") === 0) row.className = "total";
        totals.appendChild(row);
      });
    blindsRow.hidden = !blinds;
    payBtn.disabled = !cart.length || !ok || !agree.checked || (blinds > 0 && !blindsAgree.checked);
  }

  var agree = page.querySelector("[data-agree]");
  var blindsAgree = page.querySelector("[data-blinds-agree]"), blindsRow = page.querySelector("[data-blinds-agree-row]");
  blindsAgree.addEventListener("change", render);
  var assemblyRow = page.querySelector("[data-assembly-row]"), assembly = page.querySelector("[data-assembly]");
  agree.addEventListener("change", render);
  page.querySelectorAll("[name=method]").forEach(function (r) { r.addEventListener("change", render); });
  zipInput.addEventListener("input", render);

  payBtn.addEventListener("click", function () {
    error.hidden = true;
    payBtn.disabled = true;
    payBtn.textContent = "Opening secure checkout…";
    fetch(checkoutUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: load(), method: method(), zip: zipInput.value.trim(), agreed: agree.checked, assembly: assembly.checked })
    }).then(function (r) { return r.json(); }).then(function (res) {
      if (!res.url) throw new Error(res.error || "Checkout is not available right now.");
      // Remembered so the thanks page can report the order total to the Meta Pixel.
      try { localStorage.setItem(PENDING, JSON.stringify({ value: orderTotal })); } catch (e) {}
      track("InitiateCheckout", { value: orderTotal, currency: "USD", num_items: load().length });
      location.href = res.url;
    }).catch(function (e) {
      error.textContent = e.message + " Please call us and we will take your order by phone.";
      error.hidden = false;
      payBtn.textContent = "Check out";
      render();
    });
  });

  fetch("/cart-catalog.json").then(function (r) { return r.json(); }).then(function (c) { catalog = c; render(); });
})();
