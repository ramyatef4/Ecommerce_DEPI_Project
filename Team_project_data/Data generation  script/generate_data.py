#!/usr/bin/env python3
"""
Generate raw input data for the E-Commerce Data Pipeline project.

Sources produced (all written under data/raw/):
  products.json            <- REAL product catalog pulled from the DummyJSON REST API
  customers.csv            <- synthetic customers (CSV)
  customers_update.csv     <- later snapshot where some customers changed city (for SCD Type 2)
  orders.json              <- synthetic orders (JSON)
  order_items.csv          <- synthetic order lines, using real product IDs/prices from the API
  batches/orders_YYYY_MM.json and batches/order_items_YYYY_MM.csv
                           <- same orders split by month (for incremental-load demos)

Deliberate data problems are injected so the Validate / Transform steps have real work to do:
  duplicate rows, missing emails, mixed date formats, inconsistent country spelling/casing,
  negative quantities, missing unit prices, order items pointing to non-existent products,
  orders pointing to non-existent customers.

Requires: pip install phonenumbers   (used so every generated phone number is a real, valid number)

Usage:
  python scripts/generate_data.py                      # fetch products from the API
  python scripts/generate_data.py --offline            # no internet: use a synthetic catalog
  python scripts/generate_data.py --orders 8000 --customers 1500 --seed 7
"""
import argparse
import csv
import json
import random
import sys
import urllib.request
from collections import defaultdict

try:
    import phonenumbers  # pip install phonenumbers
except ImportError:
    sys.exit("This script needs the 'phonenumbers' package to generate valid phone numbers.\n"
             "Install it with:  pip install phonenumbers")
from datetime import date, datetime, timedelta
from pathlib import Path

API_URL = "https://dummyjson.com/products?limit=0&select=id,title,price,category,brand,stock,rating"

FIRST_NAMES = ["Ahmed", "Mohamed", "Mahmoud", "Omar", "Youssef", "Karim", "Ali", "Hassan", "Mostafa", "Tarek",
               "Sara", "Mariam", "Nour", "Salma", "Hana", "Laila", "Dina", "Yasmin", "Farida", "Mona",
               "Lukas", "Anna", "Jonas", "Lea", "John", "Emily", "Michael", "Sophie", "Omar", "Fatima"]
LAST_NAMES = ["Hassan", "Ibrahim", "Mansour", "Samy", "Nabil", "Farouk", "Khalil", "Saad", "Adel", "Fathy",
              "Mueller", "Schmidt", "Weber", "Smith", "Brown", "Johnson", "Al-Farsi", "Haddad", "Nasser", "Aziz"]
LOCATIONS = {
    "Egypt": ["Cairo", "Giza", "Alexandria", "Beni Suef", "Mansoura", "Luxor", "Aswan"],
    "Saudi Arabia": ["Riyadh", "Jeddah", "Dammam"],
    "United Arab Emirates": ["Dubai", "Abu Dhabi", "Sharjah"],
    "Germany": ["Berlin", "Munich", "Hamburg"],
    "United States": ["New York", "Austin", "Seattle"],
}
COUNTRY_WEIGHTS = [0.5, 0.15, 0.15, 0.1, 0.1]
COUNTRY_VARIANTS = {
    "Egypt": ["Egypt", "egypt", "EGYPT", "EG", "Egypt "],
    "Saudi Arabia": ["Saudi Arabia", "saudi arabia", "KSA", "Saudi Arabia "],
    "United Arab Emirates": ["United Arab Emirates", "UAE", "uae"],
    "Germany": ["Germany", "germany", "DE"],
    "United States": ["United States", "USA", "us", "United States "],
}
STATUSES = ["delivered", "shipped", "processing", "cancelled", "returned"]
STATUS_WEIGHTS = [0.70, 0.12, 0.08, 0.07, 0.03]
PAYMENT_METHODS = ["credit_card", "cash_on_delivery", "paypal", "bank_transfer", "wallet"]

# Date formats used to "scramble" date columns. Rule for the pipeline: slash/dash/dot dates are DAY-FIRST
# (DD/MM/YYYY), never month-first, so every value can be parsed unambiguously.
DATE_FORMATS = [
    "%Y-%m-%d",    # 2025-01-19  (the clean ISO format)
    "%d/%m/%Y",    # 19/01/2025
    "%d-%m-%Y",    # 19-01-2025
    "%d.%m.%Y",    # 19.01.2025
    "%Y/%m/%d",    # 2025/01/19
    "%d %B %Y",    # 19 January 2025
    "%b %d, %Y",   # Jan 19, 2025
    "%d-%b-%y",    # 19-Jan-25
    "%Y%m%d",      # 20250119
]


def scramble_date(iso_value, rng):
    """Rewrite an ISO date in a random NON-ISO format."""
    return date.fromisoformat(iso_value).strftime(rng.choice(DATE_FORMATS[1:]))


def parse_any_date(value):
    """Parse any of DATE_FORMATS; returns a date or None."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            pass
    return None


def fetch_products(offline: bool, rng: random.Random):
    if not offline:
        try:
            req = urllib.request.Request(API_URL, headers={"User-Agent": "ecommerce-pipeline-student-project"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.load(resp)
            products = data["products"]
            if not products:
                raise ValueError("API returned no products")
            print(f"[api] fetched {len(products)} products from DummyJSON")
            return products, "dummyjson_api"
        except Exception as exc:  # network blocked, API down, etc.
            sys.exit(f"[api] could not reach DummyJSON ({exc}).\n"
                     f"      Check your internet connection, or run with --offline to use a synthetic catalog.")
    categories = ["beauty", "groceries", "laptops", "smartphones", "furniture", "home-decoration",
                  "mens-shirts", "womens-bags", "sports-accessories", "kitchen-accessories"]
    products = []
    for pid in range(1, 101):
        cat = categories[(pid - 1) % len(categories)]
        products.append({"id": pid, "title": f"Synthetic {cat} item {pid}", "category": cat,
                         "brand": f"Brand{rng.randint(1, 15)}", "price": round(rng.uniform(4, 1500), 2),
                         "stock": rng.randint(0, 200), "rating": round(rng.uniform(2.5, 5), 1)})
    print("[offline] using a SYNTHETIC product catalog (not from the API)")
    return products, "synthetic_offline"


REGION = {"Egypt": "EG", "Saudi Arabia": "SA", "United Arab Emirates": "AE", "Germany": "DE", "United States": "US"}
# loose candidate patterns; every candidate is checked by libphonenumber before it is accepted
_CANDIDATE = {
    "Egypt": lambda r: f"+20{r.choice(['10', '11', '12', '15'])}{r.randint(10000000, 99999999)}",
    "Saudi Arabia": lambda r: f"+9665{r.randint(0, 9)}{r.randint(1000000, 9999999)}",
    "United Arab Emirates": lambda r: f"+9715{r.choice([0, 2, 4, 5, 6, 8])}{r.randint(1000000, 9999999)}",
    "Germany": lambda r: f"+49{r.choice(['151', '152', '157', '160', '162', '163', '170', '171', '175'])}{r.randint(1000000, 99999999)}",
    "United States": lambda r: f"+1{r.randint(200, 999)}{r.randint(200, 999)}{r.randint(1000, 9999)}",
}
_OK_TYPES = {phonenumbers.PhoneNumberType.MOBILE, phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE}


def make_phone(country, rng):
    """A REAL, valid mobile number (checked with libphonenumber) in E.164 format."""
    for _ in range(2000):
        cand = _CANDIDATE[country](rng)
        n = phonenumbers.parse(cand, None)
        if phonenumbers.is_valid_number(n) and phonenumbers.number_type(n) in _OK_TYPES:
            return cand
    raise RuntimeError(f"could not generate a valid phone number for {country}")


def phone_variant(e164, country, rng):
    """Realistic ways people type the same number (used as injected defects)."""
    digits = e164[1:]
    cc = {"Egypt": "20", "Saudi Arabia": "966", "United Arab Emirates": "971",
          "Germany": "49", "United States": "1"}[country]
    national = digits[len(cc):]
    style = rng.choice(["spaces", "dashes", "local", "00prefix", "nocode", "parens"])
    if style == "spaces":
        return f"+{cc} {national[:3]} {national[3:6]} {national[6:]}"
    if style == "dashes":
        return f"+{cc}-{national[:3]}-{national[3:]}"
    if style == "local":    # trunk-zero local format, e.g. 01012345678
        return f"0{national}" if country != "United States" else national
    if style == "00prefix":
        return f"00{digits}"
    if style == "nocode":
        return national
    return f"+{cc} ({national[:3]}) {national[3:]}"


def make_customers(n, rng, today):
    rows = []
    for i in range(1, n + 1):
        first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        country = rng.choices(list(LOCATIONS), COUNTRY_WEIGHTS)[0]
        city = rng.choice(LOCATIONS[country])
        signup = today - timedelta(days=rng.randint(400, 1100))
        rows.append({
            "customer_id": f"C{i:05d}",
            "first_name": first,
            "last_name": last,
            "email": f"{first}.{last}{i}@gmail.com".lower().replace("-", ""),
            "phone": make_phone(country, rng),
            "city": city,
            "country": country,
            "signup_date": signup.isoformat(),
        })
    return rows


def make_orders(n_orders, customers, products, rng, start, end):
    span = (end - start).days
    orders, items = [], []
    for i in range(1, n_orders + 1):
        oid = f"ORD{i:06d}"
        draw = rng.randint(0, span)
        c = rng.choice(customers)
        # an order can never be dated before the customer signed up
        lo = max(start, date.fromisoformat(c["signup_date"]))
        odate = lo + timedelta(days=int(draw / span * (end - lo).days))
        cust = c["customer_id"]
        orders.append({
            "order_id": oid,
            "customer_id": cust,
            "order_date": odate.isoformat(),
            "status": rng.choices(STATUSES, STATUS_WEIGHTS)[0],
            "payment_method": rng.choice(PAYMENT_METHODS),
        })
        for line in range(1, rng.choices([1, 2, 3, 4], [0.5, 0.3, 0.15, 0.05])[0] + 1):
            p = rng.choice(products)
            items.append({
                "order_id": oid,
                "order_line": line,
                "product_id": p["id"],
                "quantity": rng.choices([1, 2, 3, 4, 5], [0.55, 0.25, 0.1, 0.06, 0.04])[0],
                "unit_price": p["price"],
                "discount": rng.choice([0, 0, 0, 0, 5, 10, 15, 20]),  # percent
            })
    return orders, items


def inject_defects(customers, orders, items, products, rng, phone_mess=0.12, phone_missing=0.03,
                   date_mess=0.35, date_missing=0.03):
    stats = defaultdict(int)

    # --- customers ---
    for c in customers:
        # phone: mostly clean E.164; a small, known share is badly formatted or missing
        r = rng.random()
        if r < phone_mess:
            c["phone"] = phone_variant(c["phone"], c["country"], rng); stats["customers: phone format variant"] += 1
        elif r < phone_mess + phone_missing:
            c["phone"] = ""; stats["customers: missing phone"] += 1
        r = rng.random()
        if r < date_mess:
            c["signup_date"] = scramble_date(c["signup_date"], rng); stats["customers: signup_date scrambled"] += 1
        elif r < date_mess + date_missing:
            c["signup_date"] = ""; stats["customers: missing signup_date"] += 1
        if rng.random() < 0.03:
            c["email"] = ""; stats["customers: missing email"] += 1
        if rng.random() < 0.02:
            c["city"] = ""; stats["customers: missing city"] += 1
        if rng.random() < 0.25:  # inconsistent country spelling / casing
            c["country"] = rng.choice(COUNTRY_VARIANTS[c["country"]]); stats["customers: country variant"] += 1
        if rng.random() < 0.05:
            c["first_name"] = c["first_name"].upper(); stats["customers: uppercase name"] += 1
    dup = rng.sample(customers, int(len(customers) * 0.02))
    customers.extend(dict(d) for d in dup); stats["customers: duplicate rows"] = len(dup)

    # --- orders ---
    for o in orders:
        r = rng.random()
        if r < date_mess:
            o["order_date"] = scramble_date(o["order_date"], rng); stats["orders: order_date scrambled"] += 1
        elif r < date_mess + date_missing:
            o["order_date"] = ""; stats["orders: missing order_date"] += 1
        if rng.random() < 0.01:
            o["customer_id"] = f"C{rng.randint(90000, 99999)}"; stats["orders: orphan customer_id"] += 1
        if rng.random() < 0.03:
            o["status"] = o["status"].upper(); stats["orders: uppercase status"] += 1
    dup = rng.sample(orders, int(len(orders) * 0.02))
    orders.extend(dict(d) for d in dup); stats["orders: duplicate rows"] = len(dup)

    # --- items ---
    for it in items:
        if rng.random() < 0.005:
            it["quantity"] = -abs(it["quantity"]); stats["items: negative quantity"] += 1
        if rng.random() < 0.01:
            it["unit_price"] = ""; stats["items: missing unit_price"] += 1
        if rng.random() < 0.005:
            it["product_id"] = rng.randint(9000, 9999); stats["items: orphan product_id"] += 1
    dup = rng.sample(items, int(len(items) * 0.01))
    items.extend(dict(d) for d in dup); stats["items: duplicate rows"] = len(dup)

    rng.shuffle(orders); rng.shuffle(items)
    return stats


def make_customer_updates(customers_clean, rng, today):
    """Later snapshot: ~8% of customers moved city (SCD Type 2 demo)."""
    rows = []
    for c in rng.sample(customers_clean, int(len(customers_clean) * 0.08)):
        new_city = rng.choice([x for x in LOCATIONS[c["country"]] if x != c["city"]] or [c["city"]])
        rows.append({**c, "city": new_city, "updated_at": (today - timedelta(days=rng.randint(1, 30))).isoformat()})
    return rows


def write_csv(path: Path, rows, fieldnames=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = fieldnames or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader(); w.writerows(rows)


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def month_key(order_date: str):
    d = parse_any_date(order_date)
    return d.strftime("%Y_%m") if d else "unknown"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/raw", help="output folder (default: data/raw)")
    ap.add_argument("--customers", type=int, default=1000)
    ap.add_argument("--orders", type=int, default=5000)
    ap.add_argument("--start", default="2025-01-01")
    ap.add_argument("--end", default="2026-10-31")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--phone-mess", type=float, default=0.12, help="share of customers with badly formatted phones (0 = none)")
    ap.add_argument("--phone-missing", type=float, default=0.03, help="share of customers with an empty phone (0 = none)")
    ap.add_argument("--date-mess", type=float, default=0.35, help="share of date values written in a non-ISO format (0 = all ISO)")
    ap.add_argument("--date-missing", type=float, default=0.03, help="share of date values left empty (0 = none)")
    ap.add_argument("--offline", action="store_true", help="skip the API and use a synthetic product catalog")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    out = Path(args.out)
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)

    products, source = fetch_products(args.offline, rng)
    write_json(out / "products.json", {"source": source, "products": products})

    customers = make_customers(args.customers, rng, end)
    customers_clean = [dict(c) for c in customers]
    orders, items = make_orders(args.orders, customers, products, rng, start, end)
    stats = inject_defects(customers, orders, items, products, rng, args.phone_mess, args.phone_missing,
                           args.date_mess, args.date_missing)
    updates = make_customer_updates(customers_clean, rng, end)
    for u in updates:  # the update snapshot gets scrambled dates too
        for col in ("signup_date", "updated_at"):
            if rng.random() < args.date_mess:
                u[col] = scramble_date(u[col], rng)

    write_csv(out / "customers.csv", customers)
    write_csv(out / "customers_update.csv", updates)
    write_json(out / "orders.json", orders)
    write_csv(out / "order_items.csv", items)

    # monthly batches (for incremental-loading demos)
    by_month_orders, by_month_ids = defaultdict(list), {}
    for o in orders:
        k = month_key(o["order_date"]); by_month_orders[k].append(o); by_month_ids[o["order_id"]] = k
    by_month_items = defaultdict(list)
    for it in items:
        by_month_items[by_month_ids.get(it["order_id"], "unknown")].append(it)
    for k, rows in sorted(by_month_orders.items()):
        write_json(out / "batches" / f"orders_{k}.json", rows)
        if by_month_items[k]:
            write_csv(out / "batches" / f"order_items_{k}.csv", by_month_items[k], list(items[0].keys()))

    print(f"\nProducts source : {source} ({len(products)} products)")
    print(f"customers.csv   : {len(customers)} rows")
    print(f"customers_update: {len(updates)} rows")
    print(f"orders.json     : {len(orders)} rows")
    print(f"order_items.csv : {len(items)} rows")
    print(f"batches         : {len(by_month_orders)} monthly files per type")
    print("\nInjected defects:")
    for k in sorted(stats):
        print(f"  {k:32s} {stats[k]}")
    print(f"\nOutput folder: {out.resolve()}")


if __name__ == "__main__":
    main()
