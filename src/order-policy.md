---
layout: base.njk
title: Order, Cancellation, and Return Policy
heading: Order, Cancellation, and Return Policy
description: Bed Back & Blinds policies for online and in-store orders, cancellations, returns, delivery, shipping, and pickup.
---
<section class="section">
<div class="container narrow prose">

<p><em>Last updated December 17, 2026.</em> This policy applies to every order placed on our website. By checking out, you agree to it. Questions before you order? Call us at <a href="{{ site.phone_href }}">{{ site.phone }}</a>.</p>

<h2>Cancelling an order</h2>
<ul>
<li><strong>Within 24 hours, before we place it with the manufacturer:</strong> full refund.</li>
<li><strong>After we have ordered it from the manufacturer:</strong> we can only cancel if the manufacturer accepts it back. If they do, a 25% restocking fee applies. If they do not, the order cannot be canceled.</li>
<li><strong>Once your order has shipped, been delivered, or been picked up:</strong> it cannot be canceled. See returns below.</li>
<li><strong>Custom window treatments</strong> are made to fit your windows and cannot be canceled or returned once ordered.</li>
</ul>

<h2>Returns</h2>
<ul>
<li><strong>Mattresses, pillows, bedding, and protectors</strong> cannot be returned or exchanged once delivered, picked up, or opened, for health and hygiene reasons. Where a manufacturer offers its own comfort exchange or trial, it is handled under that manufacturer's terms, and we will help you with it.</li>
<li><strong>Furniture</strong> cannot be returned once delivered or picked up, except for defects covered under warranty.</li>
<li><strong>Clearance, floor models, and items sold as-is</strong> are final sale.</li>
</ul>

<h2>Damage and defects</h2>
<ul>
<li>Please inspect your order when it is delivered or picked up, and note any visible damage at that time.</li>
<li>Tell us about any damage within 48 hours, with photos. We will arrange a repair or replacement through the manufacturer.</li>
<li>Products are covered by the manufacturer's warranty. Bed Back & Blinds does not add a separate warranty.</li>
<li>Bed Back & Blinds handles every question about damage, delivery, and returns. Please contact us, not the manufacturer.</li>
</ul>

<h2>Delivery</h2>
<ul>
<li>We deliver within 45 miles of our Dubuque store. The delivery fee is based on the ZIP code you enter in the cart. If your delivery address is in a different ZIP code, we may adjust the fee or cancel the order with a full refund.</li>
<li>We will call you to schedule delivery. Please make sure someone 18 or older is home and the path is clear.</li>
<li>Please measure your doors, stairways, and hallways before you order. We are not responsible if an item does not fit, and it cannot be returned for that reason.</li>
<li>If a delivery cannot be completed because no one is home or the item cannot be brought in safely, a redelivery fee equal to the original delivery fee applies.</li>
<li>Delivery dates depend on the manufacturer and are estimates, not guarantees.</li>
</ul>

<h2>Shipping</h2>
<ul>
<li><strong>What ships:</strong> Tempur-Pedic mattresses, bases, and foundations, plus Malouf mattresses and bedding (pillows, sheets, protectors, and toppers){% if shop.alta.online or shop.graber.online %}, and made-to-measure blinds and shades{% endif %}. Everything else is local delivery or store pickup. If your cart has an item that cannot ship, the cart offers delivery or pickup instead.</li>
<li><strong>Where:</strong> anywhere in the lower 48 states. We cannot ship to Alaska, Hawaii, U.S. territories, or military addresses. Please ship to an address in the ZIP code you entered in the cart.</li>
<li><strong>Cost:</strong> Tempur-Pedic ships free, including white-glove delivery. Malouf mattresses ship free. Malouf bedding ships free when it adds up to $100 or more, and shipping is $15 per order below that. Sales tax is added only when the shipping address is in Iowa, at the rate for that address.</li>
<li><strong>How it ships:</strong> straight from the manufacturer. Malouf mattresses arrive compressed in a box, and Malouf bedding ships by UPS. Tempur-Pedic mattresses, bases, and foundations come with free white-glove delivery and setup. The delivery team will contact you to schedule it.</li>
<li><strong>When:</strong> ship times depend on the manufacturer. After you order, we will tell you when to expect it to ship.</li>
<li><strong>Tracking:</strong> we will email you the tracking number or delivery details once your order ships.</li>
<li><strong>Damage in transit:</strong> tell us within 48 hours of delivery, with photos. We will handle the claim with the carrier and the manufacturer.</li>
</ul>

{% if shop.alta.online or shop.graber.online %}<h2>Made-to-measure blinds and shades</h2>
<ul>
<li><strong>Measurements:</strong> you enter your own measurements when you order. Blinds and shades are made to the exact sizes you enter, so please follow the measuring guide on each order page. If you would rather we measure, book a free in-home consultation near Dubuque.</li>
<li><strong>Final sale:</strong> blinds and shades ordered online are custom made and are final sale. Once you pay, we place the order with the manufacturer (Alta or Graber), and it cannot be canceled, returned, or exchanged.</li>
<li><strong>Fit:</strong> if a blind or shade does not fit because of the measurements you entered, a remake is at your cost. If it does not fit because of a manufacturing error, or a measurement we took during an in-home consultation, we will have it remade at no charge.</li>
<li><strong>Colors:</strong> colors on screen can look different from the real fabric. Samples are in our Dubuque showroom.</li>
<li><strong>Getting it:</strong> the manufacturer ships your blinds and shades to your home anywhere in the lower 48 states. Shipping and handling is {{ shop.alta.ship_first | money }} for the first blind in your order and {{ shop.alta.ship_each | money }} for each one after, counting Alta and Graber together{% if shop.graber.online %}, plus {{ shop.graber.oversize_fee | money }} for each Graber blind or shade over {{ shop.graber.oversize_w }}" wide{% endif %}. Sales tax applies to the blinds only, not to shipping and handling. Store pickup and local delivery are not offered for an order of only blinds. If your order also has furniture or a mattress, the blinds come with that pickup or delivery at no extra charge.</li>
<li><strong>Installing:</strong> you install your blinds and shades yourself. They come with mounting brackets and screws, and installation videos are on <a href="https://www.youtube.com/c/altawindowfashions" target="_blank" rel="noopener">Alta's YouTube channel</a>{% if shop.graber.online %} and <a href="https://www.youtube.com/user/GraberBlinds" target="_blank" rel="noopener">Graber's YouTube channel</a>{% endif %}.</li>
<li><strong>Warranty:</strong> the manufacturer's warranty applies. Contact us, not the manufacturer, about any problem and we will handle it.</li>
</ul>

{% endif %}<h2>Store pickup</h2>
<ul>
<li>We will call you when your order is ready. Please bring your order confirmation and a vehicle that fits your items.</li>
<li>Orders not picked up within 30 days of our call may be canceled, with a 25% restocking fee taken from the refund.</li>
</ul>

<h2>Prices and availability</h2>
<ul>
<li>We work hard to keep prices and stock up to date. If a price is listed in error or an item is no longer available, we may cancel the order and refund you in full.</li>
<li>Sale prices apply only during the dates of the sale.</li>
</ul>

<h2>Refunds</h2>
<ul>
<li>Refunds go back to the card you paid with, usually within 10 business days of approval.</li>
<li>If there is a problem with your order, please call us first so we can make it right.</li>
</ul>

</div>
</section>
