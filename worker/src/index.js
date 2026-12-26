// Checkout for bedbackandblinds.com. The cart page posts { items, method, zip } here,
// and this creates a Stripe Checkout session and returns its URL.
// Prices, delivery fees, and the pickup tax rate all come from the live site's
// /cart-catalog.json, so nothing the browser sends can change what is charged.
// Made-to-measure Alta blinds are priced by the site's own alta-price.js (bundled in by wrangler).
import "../../src/assets/js/alta-price.js";

const SITE = "https://www.bedbackandblinds.com";
// Stripe tax codes: general goods (furniture, mattresses, bedding, blinds), and nontaxable
// (shipping, handling, delivery, and the pickup tax line itself).
const GOODS = "txcd_99999999";
const NONTAXABLE = "txcd_00000000";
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

async function createCheckout({ items, method, zip, agreed, assembly }, env) {
  if (agreed !== true) throw new Error("Please agree to the order policy before checking out.");
  const res = await fetch(`${SITE}/cart-catalog.json`, { cf: { cacheTtl: 300 } });
  if (!res.ok) throw new Error("Checkout is not available right now.");
  const catalog = await res.json();

  if (!Array.isArray(items) || !items.length) throw new Error("Your cart is empty.");
  if (items.length > 50) throw new Error("That's too many items for one order.");
  const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Chicago" }).format(new Date());
  const cents = (dollars) => Math.round(dollars * 100);

  let subtotal = 0, parcel = 0, allShip = true, blinds = 0, oversize = 0;
  const itemOf = (id) => {
    const k = String(id).slice(0, 2);
    return k === "a:" ? globalThis.altaItem(catalog.alta, id) : k === "g:" ? globalThis.altaItem(catalog.graber, id) : catalog.items[id];
  };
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
    if (item.alta) blinds += quantity;
    if (item.oversize) oversize += quantity;
    return { price_data: { currency: "usd", unit_amount: each, product_data: { name: item.name.slice(0, 250), images: [SITE + item.image], tax_code: GOODS } , tax_behavior: "exclusive" }, quantity };
  });

  // Sales tax is on the items only, never on shipping, handling, or delivery.
  // Pickup: the store's own rate (catalog.tax_rate), as its own line.
  // Delivery and shipping: Stripe Tax works out the rate from the delivery address
  // (Iowa only, since that is the only state the store is registered in).
  const prefix = Number(String(zip || "").slice(0, 3));
  if (method === "pickup") {
    lines.push({ price_data: { currency: "usd", unit_amount: Math.round(subtotal * catalog.tax_rate), product_data: { name: catalog.tax_label, tax_code: NONTAXABLE }, tax_behavior: "exclusive" }, quantity: 1 });
  }

  // Blinds ship from Alta or Graber (customers install them themselves): ship_first for the first
  // blind, ship_each for each one after, plus Graber's oversize fee for each blind over its long-box width.
  const alta = catalog.alta || catalog.graber || {};
  const oversizeFee = oversize && catalog.graber ? oversize * cents(catalog.graber.oversize_fee) : 0;

  const params = {
    mode: "payment",
    line_items: lines,
    phone_number_collection: { enabled: true },
    success_url: `${SITE}/order-thanks/`,
    cancel_url: `${SITE}/cart/`,
    metadata: { method, zip: method === "delivery" ? zip : "", agreed_to_policy: `${SITE}/order-policy/ (${today})` },
  };

  if (method !== "ship" && blinds > 0 && items.every(({ id }) => /^[ag]:/.test(String(id))))
    throw new Error("Blinds and shades ship to your home from the manufacturer. Please choose shipping.");
  if (method === "delivery") {
    const miles = catalog.zips[zip];
    const zone = miles != null && catalog.delivery.find((d) => miles <= d.max_miles);
    if (!zone) throw new Error("We only deliver within 45 miles of our Dubuque store.");
    params.metadata.miles = String(miles);
    params.shipping_address_collection = { allowed_countries: ["US"] };
    params.shipping_options = [{ shipping_rate_data: { type: "fixed_amount", display_name: zone.label, fixed_amount: { amount: cents(zone.fee), currency: "usd" }, tax_behavior: "exclusive", tax_code: NONTAXABLE } }];
    params.automatic_tax = { enabled: true };
    params.custom_text = { shipping_address: { message: `Delivery is priced for ZIP code ${zip}. Please enter an address in that ZIP code. We will call to schedule delivery and set up.${blinds ? " Blinds and shades are made to the sizes you entered and are final sale." : ""}` } };
  } else if (method === "ship") {
    // UPS shipping, lower 48 states only, straight from the manufacturer. The store places the
    // order on the Tempur Sealy or Malouf portal with the shipping address from the Stripe order.
    // Bed in a Box ships free; Malouf bedding ships free once it reaches parcel.free_over.
    if (!allShip) throw new Error("Something in your cart cannot ship. Choose pickup or delivery.");
    const shipFee = (parcel > 0 && parcel < cents(catalog.parcel.free_over) ? cents(catalog.parcel.fee) : 0) + (blinds ? cents(alta.ship_first || alta.ship_each || 0) + (blinds - 1) * cents(alta.ship_each || 0) + oversizeFee : 0);
    const p = prefix;
    if (!/^\d{5}$/.test(zip) || (p >= 6 && p <= 9) || (p >= 90 && p <= 98) || p === 340 || (p >= 962 && p <= 969) || p >= 995) {
      throw new Error("We only ship to the lower 48 states.");
    }
    params.metadata.zip = zip;
    params.shipping_address_collection = { allowed_countries: ["US"] };
    params.shipping_options = [{ shipping_rate_data: { type: "fixed_amount", display_name: blinds ? "Shipping and handling" : catalog.ship_label, fixed_amount: { amount: shipFee, currency: "usd" }, tax_behavior: "exclusive", tax_code: NONTAXABLE } }];
    params.automatic_tax = { enabled: true };
    params.custom_text = { shipping_address: { message: `Sales tax is worked out from this address (Iowa addresses only). Your order ships straight from the manufacturer. We will send tracking or delivery details once it ships.` } };
  } else if (method === "pickup") {
    params.custom_text = { submit: { message: `${catalog.pickup_label}. We will call when your order is ready.${blinds ? " Blinds and shades are made to the sizes you entered and are final sale." : ""}` } };
  } else {
    throw new Error("Choose pickup or delivery.");
  }

  // Copy the order summary onto the payment itself, so the Payments list in Stripe
  // shows what was bought and how it goes out without opening each order.
  const how = method === "pickup" ? "Pickup" : method === "delivery" ? `Delivery (ZIP ${zip})` : `Ship (ZIP ${zip})`;
  const what = items.map(({ id, qty }) => `${itemOf(id).name} x${Math.floor(Number(qty))}`).join("; ");
  // The customer asked about assembly: flag it so the store calls with a price (nothing is charged for it here).
  if (assembly === true) params.metadata.assembly = "Customer wants assembly. Call with the assembly fee.";
  params.payment_intent_data = { description: `${assembly === true ? "ASSEMBLY REQUESTED. " : ""}${how}: ${what}`.slice(0, 1000), metadata: params.metadata };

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
