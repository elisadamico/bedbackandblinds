// Site search: loads /search-index.json and matches every word typed against titles, brands, and details.
(function () {
  var root = document.querySelector("[data-search-page]");
  if (!root) return;
  var input = root.querySelector("[data-search-input]");
  var status = root.querySelector("[data-search-status]");
  var grid = root.querySelector("[data-search-results]");
  var pagesList = root.querySelector("[data-search-pages]");
  var more = root.querySelector("[data-search-more]");
  var q = new URLSearchParams(location.search).get("q") || "";
  input.value = q;
  var PAGE = 48, shown = 0, hits = [];

  function norm(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " "); }
  // Plural and singular both match ("sheets" finds "sheet", "dressers" finds "dresser").
  function stem(w) { return w.length > 3 ? w.replace(/(ies)$/, "y").replace(/(es|s)$/, "") : w; }
  function money(n) { return "$" + n.toLocaleString("en-US", n % 1 ? { minimumFractionDigits: 2, maximumFractionDigits: 2 } : {}); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  function card(r) {
    var price = r.p ? '<p class="product-price">' + (r.f ? '<span class="from">From</span> ' : "") + money(r.p) + "</p>" : '<p class="product-price"><span>Ask about price</span></p>';
    return '<article class="product-card"><a class="product-thumb" href="' + r.u + '">' + (r.i ? '<img src="' + esc(r.i) + '" alt="" loading="lazy">' : "") +
      '</a><div class="product-body"><p class="product-brand">' + esc(r.b) + '</p><h3><a href="' + r.u + '">' + esc(r.t) + "</a></h3>" + price + "</div></article>";
  }
  function showMore() {
    grid.insertAdjacentHTML("beforeend", hits.slice(shown, shown + PAGE).map(card).join(""));
    shown += PAGE;
    more.hidden = shown >= hits.length;
  }
  more.addEventListener("click", showMore);

  if (!q.trim()) { status.textContent = "Type what you're looking for, like \"queen mattress\", \"sheets\", or \"dresser\"."; input.focus(); return; }
  status.textContent = "Searching…";
  fetch("/search-index.json").then(function (r) { return r.json(); }).then(function (items) {
    var words = norm(q).split(" ").filter(Boolean).map(stem);
    var scored = [];
    items.forEach(function (r) {
      var title = norm(r.t), all = " " + title + " " + norm(r.b) + " " + norm(r.k) + " ";
      var tw = all.split(" ").map(stem).join(" ");
      if (!words.every(function (w) { return tw.indexOf(" " + w) > -1 || all.indexOf(w) > -1; })) return;
      var tws = " " + title.split(" ").map(stem).join(" ") + " ";
      var ty = " " + norm(r.y).split(" ").map(stem).join(" ") + " ";
      var score = words.filter(function (w) { return tws.indexOf(" " + w) > -1; }).length * 10 + words.filter(function (w) { return ty.indexOf(" " + w + " ") > -1; }).length * 15 + (r.b === "Page" ? 5 : 0) + (r.p ? 2 : 0) + (norm(r.b).indexOf(words[0]) === 0 ? 3 : 0);
      scored.push({ r: r, s: score });
    });
    scored.sort(function (a, b) { return b.s - a.s; });
    var pages = scored.filter(function (x) { return x.r.b === "Page"; }).map(function (x) { return x.r; });
    hits = scored.filter(function (x) { return x.r.b !== "Page"; }).map(function (x) { return x.r; });
    if (pages.length) {
      pagesList.innerHTML = pages.slice(0, 6).map(function (p) { return '<li><a href="' + p.u + '">' + esc(p.t) + "</a></li>"; }).join("");
      pagesList.hidden = false;
    }
    var n = hits.length;
    status.textContent = n ? n.toLocaleString() + (n === 1 ? " item" : " items") + " for \u201c" + q + "\u201d" :
      (pages.length ? "No products for \u201c" + q + "\u201d, but these pages may help." : "Nothing found for \u201c" + q + "\u201d. Try fewer words, or call us and we'll help.");
    showMore();
  }).catch(function () { status.textContent = "Search didn't load. Please try again."; });
})();
