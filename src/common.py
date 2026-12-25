"""Shared paths and CSV loading for Mini #37 (SAMPLE data only)."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
OUTPUTS = ROOT / "outputs"
ORDERS_CSV = DATA_RAW / "orders_SAMPLE.csv"
CUSTOMERS_CSV = DATA_RAW / "customers_SAMPLE.csv"
DB_PATH = ROOT / "data" / "indigo_basket_validation_SAMPLE.db"

ORDER_COLUMNS = [
    "order_id", "customer_id", "order_date", "channel", "status",
    "quantity", "unit_price_pkr", "discount_pct", "total_pkr",
    "payment_method", "customer_email", "delivery_postcode",
    "delivery_date",
]
CUSTOMER_COLUMNS = [
    "customer_id", "full_name", "email", "city", "segment",
    "signup_date", "loyalty_points",
]
REFERENCE_DATE = "2026-12-21"  # the "today" freshness is judged against


def load_csv(path):
    """Return (fieldnames, rows) with rows as dicts of raw strings.

    A '_row' key (1-based data-row number) is added to each row so
    failing-row reports can point at an exact source line even when
    order_id itself is duplicated or malformed.
    """
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = []
        for i, row in enumerate(reader, start=1):
            row["_row"] = i
            rows.append(row)
        return list(reader.fieldnames or []), rows


def load_orders():
    return load_csv(ORDERS_CSV)


def load_customers():
    return load_csv(CUSTOMERS_CSV)


def write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
