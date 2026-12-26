---
layout: base.njk
title: Graber Blinds, Shades, Shutters & Drapery
---
<section class="section">
<div class="container">
<img class="brand-logo" src="/assets/img/brands/graber.jpg" alt="Graber">
<div class="spotlight">
<p class="spotlight-kicker">Featured from Graber</p>
<div class="spotlight-grid">
<article class="spotlight-card">
<div class="spotlight-media" role="group" aria-roledescription="carousel" aria-label="Pleated shade photos">
<img class="spotlight-slide is-active" src="/assets/img/windows/graber-featured-pleated-1.jpg" alt="White Graber pleated shades on a kitchen window and skylight">
<img class="spotlight-slide" src="/assets/img/windows/graber-featured-pleated-2.jpg" alt="White top-down/bottom-up Graber pleated shades in a teal dining room" loading="lazy">
<button type="button" class="spotlight-arrow prev" aria-label="Previous photo">&#8249;</button>
<button type="button" class="spotlight-arrow next" aria-label="Next photo">&#8250;</button>
<div class="spotlight-dots" aria-hidden="true"><span class="is-active"></span><span></span></div>
</div>
<div class="spotlight-body">
<h2>Pleated Shades</h2>
<p>Crisp pleats in a wide range of colors and patterns. Add a privacy or blackout liner for more light control, or choose top-down/bottom-up to let light in while keeping your privacy.</p>
<ul>
<li>1" and 2" pleat sizes</li>
<li>Sheer and light-filtering fabrics, with privacy or blackout liners</li>
<li>Cordless, continuous loop or motorized lift</li>
</ul>
<a class="btn" href="/contact/?about={{ 'Graber Pleated Shades' | urlencode }}#form">Ask about Pleated Shades</a>
</div>
</article>
<article class="spotlight-card">
<div class="spotlight-media" role="group" aria-roledescription="carousel" aria-label="Fresco roman shade photos">
<img class="spotlight-slide is-active" src="/assets/img/windows/graber-featured-fresco-1.jpg" alt="Looped Graber Fresco Roman shade in a living room">
<img class="spotlight-slide" src="/assets/img/windows/graber-featured-fresco-2.jpg" alt="White flat Graber Fresco Roman shades on tall windows" loading="lazy">
<button type="button" class="spotlight-arrow prev" aria-label="Previous photo">&#8249;</button>
<button type="button" class="spotlight-arrow next" aria-label="Next photo">&#8250;</button>
<div class="spotlight-dots" aria-hidden="true"><span class="is-active"></span><span></span></div>
</div>
<div class="spotlight-body">
<h2>Fresco Roman Shades</h2>
<p>Soft like drapery but working like a shade, Fresco Romans bring warmth and clean lines to any room. Choose flat folds for a sleek look or looped folds for a softer, cascading one.</p>
<ul>
<li>Flat or looped styles</li>
<li>Sheer, light-filtering and room-darkening fabrics</li>
<li>Cordless or motorized lift</li>
</ul>
<a class="btn" href="/contact/?about={{ 'Graber Fresco Roman Shades' | urlencode }}#form">Ask about Fresco Roman Shades</a>
</div>
</article>
</div>
</div>
<div class="tiles">
<div class="tile"><img src="/assets/img/site/shades.jpg" alt="Graber shades" loading="lazy"><h3>Shades</h3><p>Available in a wide selection of superior fabrics and materials with solutions for privacy, light control, and protection from UV rays.</p></div>
<div class="tile"><img src="/assets/img/site/binds.jpg" alt="Graber blinds" loading="lazy"><h3>Blinds</h3><p>Blinds offer precise light control with customized, easy-to-operate slats in a range of high-quality materials for every environment, lifestyle, and budget.</p></div>
<div class="tile"><img src="/assets/img/site/shutters.jpg" alt="Graber shutters" loading="lazy"><h3>Shutters</h3><p>Meticulously crafted to resist warping and cracking, shutters are finished to give your space a refined look.</p></div>
<div class="tile"><img src="/assets/img/site/drapery.jpg" alt="Graber drapery" loading="lazy"><h3>Drapery</h3><p>Elegantly designed fabric curtains and top treatments add a sophisticated option for light control and privacy.</p></div>
</div>
<p class="center" style="margin-top:1.5rem"><a class="btn" href="{{ site.consultation_form }}">Schedule a Complimentary Consultation</a></p>
</div>
</section>
{% if shop.graber.online and shop.checkout_url %}<section class="section section-soft" id="order-online"><div class="container">
<div class="section-head"><h2>Order Graber Online</h2><p>Made to your measurements. Each order page has a step-by-step measuring guide. Online orders are final sale.</p></div>
<div class="product-grid">{% for ap in graber.products %}<article class="product-card"><a class="product-thumb" href="{{ shop.graber.base }}{{ ap.slug }}/"><img src="{{ ap.image }}" alt="Graber {{ ap.name }}" loading="lazy"></a><div class="product-body"><p class="product-brand">Graber · Made to measure</p><h3><a href="{{ shop.graber.base }}{{ ap.slug }}/">{{ ap.name }}</a></h3><p class="product-price"><span class="from">From</span> {{ ap | altaFrom(graber, shop.graber) | money }}</p><div class="card-cart"><a class="btn" href="{{ shop.graber.base }}{{ ap.slug }}/">Price my windows</a></div></div></article>{% endfor %}</div>
</div></section>
{% endif %}{% set lines = windowlines["graber"] %}{% set lines_brand = "Graber" %}{% set lines_title = "Graber Products" %}
{% include "window-lines.njk" %}

<section class="section section-cyan"><div class="container center"><h2>Preview the Roman Shade Option</h2>
<iframe class="video" loading="lazy" src="https://www.youtube-nocookie.com/embed/No7ZHj0VBD8" title="Graber Roman shades" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></div></section>
