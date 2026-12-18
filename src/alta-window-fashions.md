---
layout: base.njk
title: Alta Window Fashions
---
<section class="section">
<div class="container">
<img class="brand-logo" src="/assets/img/brands/alta.png" alt="Alta Window Fashions">
<div class="split">
<div><img class="rounded" src="/assets/img/site/alta-banner.jpg" alt="Living room with Alta honeycomb shades" loading="lazy"><p class="center" style="margin-top:1rem"><a class="btn" href="{{ site.consultation_form }}">Schedule a Complimentary Consultation</a></p></div>
<div class="prose">

## Why Choose Alta?

**Epic expertise.** We take our customers' experiences very personally. After all, we are part of your most personal space. Your home. For over four decades, we have delivered on our promise of enduring style and quality. With Alta, you have a partner for life.

## Innovative &amp; Affordable. Really.

**Honeycomb shades.** Our Honeycomb Shades offer the ultimate in, well...everything. Rich fabrics, in a range of colorful hues, combine cellular construction with maximum light, privacy and hush control in the most modern way. Window by window.

## Inspiring Ideas

**A quick overview.** Short on time? Do a quick flip through our [Alta Product Collections booklet](http://online.flipbuilder.com/fehr/mkqd/) for some awe-inspiring ideas.

</div>
</div>
</div>
</section>
{% if shop.alta.online and shop.checkout_url %}<section class="section section-soft" id="order-online"><div class="container">
<div class="section-head"><h2>Order Alta Online</h2><p>Made to your measurements, {{ (shop.alta.discount * 100) | round }}% off Alta's list price. We call to confirm your measurements before anything is made.</p></div>
<div class="product-grid">{% for ap in alta.products %}<article class="product-card"><a class="product-thumb" href="{{ shop.alta.base }}{{ ap.slug }}/"><img src="{{ ap.image }}" alt="Alta {{ ap.name }}" loading="lazy"></a><div class="product-body"><p class="product-brand">Alta · Made to measure</p><h3><a href="{{ shop.alta.base }}{{ ap.slug }}/">{{ ap.name }}</a></h3><p class="product-price"><span class="from">From</span> {{ ap | altaFrom(alta, shop) | money }}</p><div class="card-cart"><a class="btn" href="{{ shop.alta.base }}{{ ap.slug }}/">Price my windows</a></div></div></article>{% endfor %}</div>
</div></section>
{% endif %}{% set lines = windowlines["alta"] %}{% set lines_brand = "Alta" %}{% set lines_title = "Alta Products" %}
{% include "window-lines.njk" %}

<section class="section section-cyan"><div class="container center"><h2>Preview Our Innovative Dual Shades</h2>
<iframe class="video" loading="lazy" src="https://www.youtube-nocookie.com/embed/3xS3KHyVRSg" title="Alta Banded Shades overview" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></div></section>
<section class="section section-yellow"><div class="container center"><h2>Find Out More About Our State of the Art Automation</h2>
<iframe class="video" loading="lazy" src="https://www.youtube-nocookie.com/embed/JgUQUeFNcvA" title="Alta Automation Power Basics" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></div></section>
