// Checkout for bedbackandblinds.com. The cart page posts { items, method, zip } here,
// and this creates a Stripe Checkout session and returns its URL.
// Prices, delivery fees, and the tax rate all come from the live site's
// /cart-catalog.json, so nothing the browser sends can change what is charged.
// Made-to-measure Alta blinds are priced by the site's own alta-price.js (bundled in by wrangler).
import "../../src/assets/js/alta-price.js";

const SITE = "https://www.bedbackandblinds.com";
const ORIGINS = [SITE, "https://bedbackandblinds.com", "http://localhost:8080"];

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const cors = {
      "Access-Control-Allow-Origin": ORIGINS.includes(origin) ? origin : SITE,
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      Vary: "Origin",
    };
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });
    if (request.method !== "POST") return reply({ error: "Not found." }, 404, cors);
    try {
      const { url } = await createCheckout(await request.json(), env);
      return reply({ url }, 200, cors);
    } catch (e) {
      return reply({ error: e.message }, 400, cors);
    }
  },
};

async function createCheckout({ items, method, zip, agreed }, env) {
  if (agreed !== true) throw new Error("Please agree to the order policy before checking out.");
  const res = await fetch(`${SITE}/cart-catalog.json`, { cf: { cacheTtl: 300 } });
  if (!res.ok) throw new Error("Checkout is not available right now.");
  const catalog = await res.json();

  if (!Array.isArray(items) || !items.length) throw new Error("Your cart is empty.");
  if (items.length > 50) throw new Error("That's too many items for one order.");
  const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Chicago" }).format(new Date());
  const cents = (dollars) => Math.round(dollars * 100);

  let subtotal = 0, parcel = 0, allShip = true, blinds = 0, others = 0;
  const installs = {}; // installation fee in cents -> number of blinds
  const itemOf = (id) => (String(id).startsWith("a:") ? globalThis.altaItem(catalog.alta, id) : catalog.items[id]);
  const lines = items.map(({ id, qty }) => {
    const item = itemOf(id);
    if (!item) throw new Error("Something in your cart is no longer available. Please refresh the cart page.");
    allShip = allShip && !!(item.ship || item.alta);
    const quantity = Math.floor(Number(qty));
    if (!(quantity >= 1 && quantity <= 20)) throw new Error("Quantities must be between 1 and 20.");
    const p = item.promo;
    const each = cents(p && today >= p.start && today <= p.end ? item.price - p.off : item.price);
    subtotal += each * quantity;
    if (item.ship === "parcel") parcel += each * quantity;
    if (item.alta) {
      blinds += quantity;
      const fee = cents(globalThis.altaInstall(catalog.alta, item));
      installs[fee] = (installs[fee] || 0) + quantity;
    } else others += quantity;
    return { price_data: { currency: "usd", unit_amount: each, product_data: { name: item.name.slice(0, 250), images: [SITE + item.image] } }, quantity };
  });

  // Sales tax on the items (not on the delivery fee), as its own line. Orders shipped
  // by UPS outside Iowa aren't taxed.
  const prefix = Number(String(zip || "").slice(0, 3));
  if (method !== "ship" || (prefix >= 500 && prefix <= 528)) {
    lines.push({ price_data: { currency: "usd", unit_amount: Math.round(subtotal * catalog.tax_rate), product_data: { name: catalog.tax_label } }, quantity: 1 });
  }

  // Alta blinds: installation per blind when delivered, and shipping per blind when shipped.
  const alta = catalog.alta || {};
  if (method === "delivery" && blinds) {
    for (const [fee, n] of Object.entries(installs)) {
      const name = Number(fee) === cents(alta.install.small) ? `Installation, blind up to ${alta.install.up_to_width}" wide` :
        Number(fee) === cents(alta.install.large) ? `Installation, blind over ${alta.install.up_to_width}" wide` : "Installation, blind";
      lines.push({ price_data: { currency: "usd", unit_amount: Number(fee), product_data: { name } }, quantity: n });
    }
  }

  const params = {
    mode: "payment",
    line_items: lines,
    phone_number_collection: { enabled: true },
    success_url: `${SITE}/order-thanks/`,
    cancel_url: `${SITE}/cart/`,
    metadata: { method, zip: method === "delivery" ? zip : "", agreed_to_policy: `${SITE}/order-policy/ (${today})` },
  };

  if (method === "delivery") {
    const miles = catalog.zips[zip];
    let zone = miles != null && catalog.delivery.find((d) => miles <= d.max_miles);
    if (!zone) throw new Error("We only deliver within 45 miles of our Dubuque store.");
    // An order of only Alta blinds pays the installation trip fee instead of the delivery fee.
    if (blinds && !others) zone = { fee: alta.install.trip, label: "Installation trip fee" };
    params.metadata.miles = String(miles);
    params.shipping_address_collection = { allowed_countries: ["US"] };
    params.shipping_options = [{ shipping_rate_data: { type: "fixed_amount", display_name: zone.label, fixed_amount: { amount: cents(zone.fee), currency: "usd" } } }];
    params.custom_text = { shipping_address: { message: `Delivery is priced for ZIP code ${zip}. Please enter an address in that ZIP code. We'll call to schedule delivery and set up${blinds ? ", and to confirm your blind measurements before we order them" : ""}.` } };
  } else if (method === "ship") {
    // UPS shipping, lower 48 states only, straight from the manufacturer. The store places the
    // order on the Tempur Sealy or Malouf portal with the shipping address from the Stripe order.
    // Bed in a Box ships free; Malouf bedding ships free once it reaches parcel.free_over.
    if (!allShip) throw new Error("Something in your cart cannot ship. Choose pickup or delivery.");
    const shipFee = (parcel > 0 && parcel < cents(catalog.parcel.free_over) ? cents(catalog.parcel.fee) : 0) + blinds * cents(alta.ship_each || 0);
    const p = prefix;
    if (!/^\d{5}$/.test(zip) || (p >= 6 && p <= 9) || (p >= 90 && p <= 98) || p === 340 || (p >= 962 && p <= 969) || p >= 995) {
      throw new Error("We only ship to the lower 48 states.");
    }
    params.metadata.zip = zip;
    params.shipping_address_collection = { allowed_countries: ["US"] };
    params.shipping_options = [{ shipping_rate_data: { type: "fixed_amount", display_name: catalog.ship_label, fixed_amount: { amount: shipFee, currency: "usd" } } }];
    params.custom_text = { shipping_address: { message: `Tax was worked out for ZIP code ${zip}, so please ship to an address in that ZIP code. Your order ships straight from the manufacturer. We'll send tracking or delivery details once it ships.` } };
  } else if (method === "pickup") {
    params.custom_text = { submit: { message: `${catalog.pickup_label}. We'll call when your order is ready.${blinds ? " We'll also call first to confirm your blind measurements before we order them." : ""}` } };
  } else {
    throw new Error("Choose pickup or delivery.");
  }

  // Copy the order summary onto the payment itself, so the Payments list in Stripe
  // shows what was bought and how it goes out without opening each order.
  const how = method === "pickup" ? "Pickup" : method === "delivery" ? `Delivery (ZIP ${zip})` : `Ship (ZIP ${zip})`;
  const what = items.map(({ id, qty }) => `${itemOf(id).name} x${Math.floor(Number(qty))}`).join("; ");
  params.payment_intent_data = { description: `${how}: ${what}`.slice(0, 1000), metadata: params.metadata };

  const stripe = await fetch("https://api.stripe.com/v1/checkout/sessions", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, "Content-Type": "application/x-www-form-urlencoded" },
    body: form(params),
  });
  const session = await stripe.json();
  if (!stripe.ok) {
    console.log("Stripe error", JSON.stringify(session.error));
    throw new Error("Checkout is not available right now.");
  }
  return session;
}

// Stripe takes nested form fields, e.g. line_items[0][price_data][currency]=usd.
function form(obj, prefix, out = new URLSearchParams()) {
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}[${k}]` : k;
    if (v !== null && typeof v === "object") form(v, key, out);
    else if (v !== undefined) out.append(key, String(v));
  }
  return out.toString();
}

function reply(body, status, headers) {
  return new Response(JSON.stringify(body), { status, headers: { ...headers, "Content-Type": "application/json" } });
}
