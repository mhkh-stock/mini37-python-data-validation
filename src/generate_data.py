"""Deterministic SAMPLE generator for Mini #37.

Fictional business: Indigo Basket, a grocery-subscription store.
200 clean orders + 4 appended duplicate copies = 204 order rows,
60 clean customers. Exactly 52 rows carry one planted defect each
(48 mutated clean rows + 4 duplicate copies), designed so each
defect fails exactly one expectation in the suite:

  type drift 6 | nulls 6 | duplicate order_id 4 | range/domain 8
  format 7 | referential orphans 5 | freshness 6 | cross-column 10

Guard rules that keep defects isolated (documented in the guide):
type/range/format/referential/cross-column checks skip null or
unparseable values -- those are counted once, by the lesson that
owns them (not-null / schema-type).
"""
import random
from datetime import date, timedelta

from common import (CUSTOMER_COLUMNS, CUSTOMERS_CSV, ORDER_COLUMNS,
                    ORDERS_CSV, write_csv)

SEED = 20261225
FIRST_NAMES = ["Ayesha", "Bilal", "Fatima", "Hassan", "Iqra", "Kamran",
               "Mahnoor", "Osman", "Rabia", "Shahid", "Tania", "Umar",
               "Waqas", "Zainab", "Ali", "Hira", "Junaid", "Noor",
               "Saad", "Mehwish"]
LAST_NAMES = ["Khan", "Ahmed", "Malik", "Raza", "Shah", "Iqbal",
              "Aslam", "Farooq", "Nazir", "Qureshi"]
CITIES = ["Peshawar", "Lahore", "Karachi", "Islamabad", "Rawalpindi",
          "Faisalabad", "Multan", "Quetta"]
SEGMENTS = ["household", "student", "office", "restaurant"]
CHANNELS = ["web", "mobile_app", "store"]
STATUSES = ["delivered", "delivered", "delivered", "shipped",
            "pending", "cancelled"]
PAYMENTS = ["card", "cash", "bank_transfer"]
PRICES = [300, 500, 800, 1200, 1500, 2000, 2500, 3200, 4500, 6000]
DISCOUNTS = [0, 0, 5, 10, 10, 15, 20]


def build_customers(rng):
    customers = []
    for i in range(1, 61):
        first = FIRST_NAMES[(i * 7) % len(FIRST_NAMES)]
        last = LAST_NAMES[(i * 3) % len(LAST_NAMES)]
        customers.append({
            "customer_id": f"CUST-{i:03d}",
            "full_name": f"{first} {last}",
            "email": f"{first.lower()}.{last.lower()}{i}@example.com",
            "city": CITIES[i % len(CITIES)],
            "segment": SEGMENTS[i % len(SEGMENTS)],
            "signup_date": (date(2026, 1, 5) + timedelta(days=i * 4)).isoformat(),
            "loyalty_points": str(rng.randrange(0, 5000, 10)),
        })
    return customers


def clean_order(rng, idx, customers):
    cust = customers[rng.randrange(len(customers))]
    order_day = date(2026, 10, 1) + timedelta(days=rng.randrange(0, 81))
    status = rng.choice(STATUSES)
    qty = rng.randrange(1, 11)
    price = rng.choice(PRICES)
    discount = rng.choice(DISCOUNTS)
    total = qty * price * (100 - discount) // 100
    delivery = ""
    if status == "delivered":
        delivery = (order_day + timedelta(days=rng.randrange(2, 6))).isoformat()
    return {
        "order_id": f"ORD-{10000 + idx}",
        "customer_id": cust["customer_id"],
        "order_date": order_day.isoformat(),
        "channel": rng.choice(CHANNELS),
        "status": status,
        "quantity": str(qty),
        "unit_price_pkr": str(price),
        "discount_pct": str(discount),
        "total_pkr": str(total),
        "payment_method": rng.choice(PAYMENTS),
        "customer_email": cust["email"],
        "delivery_postcode": f"{25000 + (idx * 37) % 4000:05d}",
        "delivery_date": delivery,
    }


def retotal(row):
    """Recompute total from qty/price/discount (keeps cross-column clean)."""
    qty = int(row["quantity"]); price = int(row["unit_price_pkr"])
    disc = int(row["discount_pct"])
    row["total_pkr"] = str(qty * price * (100 - disc) // 100)


def plant_defects(orders):
    """Mutate 48 distinct rows (indices below), append 4 duplicates."""
    # Lesson 1: type drift (6)
    orders[10]["quantity"] = "two"
    orders[11]["quantity"] = "1.5"
    orders[12]["unit_price_pkr"] = "PKR 1,200"
    orders[13]["unit_price_pkr"] = "free"
    orders[14]["discount_pct"] = "10%"
    orders[15]["discount_pct"] = "ten"
    # Lesson 2: nulls (6)
    orders[20]["customer_id"] = ""
    orders[21]["customer_id"] = ""
    orders[22]["order_date"] = ""
    orders[23]["order_date"] = ""
    orders[24]["total_pkr"] = ""
    orders[25]["total_pkr"] = ""
    # Lesson 4: range / domain (8) -- totals recomputed where numeric
    orders[30]["quantity"] = "0"; retotal(orders[30])
    orders[31]["quantity"] = "-2"; retotal(orders[31])
    orders[32]["quantity"] = "999"; retotal(orders[32])
    orders[33]["discount_pct"] = "80"; retotal(orders[33])
    orders[34]["unit_price_pkr"] = "-500"; retotal(orders[34])
    orders[35]["channel"] = "fax"
    orders[36]["status"] = "lost_in_transit"
    orders[37]["payment_method"] = "cheque"
    # Lesson 5: format (7)
    orders[40]["customer_email"] = "ayesha.example.com"
    orders[41]["customer_email"] = "bilal@@example.com"
    orders[42]["customer_email"] = "fatima@example"
    orders[43]["order_id"] = "ORD123"
    orders[44]["order_id"] = "ord-10045"
    orders[45]["delivery_postcode"] = "2500"
    orders[46]["delivery_postcode"] = "25A00"
    # Lesson 6: referential orphans (5)
    for j in range(5):
        orders[50 + j]["customer_id"] = f"CUST-{901 + j}"
    # Lesson 7: freshness (6) -- delivery kept after order date
    for j, stale in enumerate(["2025-01-14", "2025-03-02",
                               "2025-06-19", "2026-02-11"]):
        row = orders[60 + j]
        row["order_date"] = stale
        if row["delivery_date"]:
            row["delivery_date"] = (date.fromisoformat(stale)
                                    + timedelta(days=3)).isoformat()
    for j, future in enumerate(["2027-02-01", "2027-03-15"]):
        row = orders[64 + j]
        row["order_date"] = future
        if row["delivery_date"]:
            row["delivery_date"] = (date.fromisoformat(future)
                                    + timedelta(days=3)).isoformat()
    # Lesson 8: cross-column (10)
    for j in range(5):
        row = orders[70 + j]
        row["total_pkr"] = str(int(row["total_pkr"]) + 500)
    delivered = [r for r in orders[80:120] if r["status"] == "delivered"]
    for row in delivered[:3]:
        row["delivery_date"] = (date.fromisoformat(row["order_date"])
                                - timedelta(days=2)).isoformat()
    for row in delivered[3:5]:
        row["delivery_date"] = ""
    # Lesson 3: duplicate order_id -- append exact copies of clean rows
    orders.extend(dict(orders[i]) for i in (0, 1, 2, 3))
    return orders


def main():
    rng = random.Random(SEED)
    customers = build_customers(rng)
    orders = [clean_order(rng, i + 1, customers) for i in range(200)]
    orders = plant_defects(orders)
    write_csv(CUSTOMERS_CSV, CUSTOMER_COLUMNS, customers)
    write_csv(ORDERS_CSV, ORDER_COLUMNS, orders)
    print(f"customers={len(customers)} orders={len(orders)} "
          f"(200 clean base, 48 mutated, 4 duplicate copies)")


if __name__ == "__main__":
    main()
