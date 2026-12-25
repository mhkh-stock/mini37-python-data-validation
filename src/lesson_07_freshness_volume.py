"""Lesson 7 -- freshness & volume anomaly expectations."""
from datetime import date, timedelta

from common import REFERENCE_DATE, load_customers, load_orders
import validation as v

LESSON = 7
TITLE = "Freshness & volume anomalies"
CONCEPT = "stale/future dates, recency, row-count and daily-volume bounds"

REFERENCE = date.fromisoformat(REFERENCE_DATE)
EARLIEST = REFERENCE - timedelta(days=90)  # 2026-09-22


def expectations(order_columns, orders, customer_columns, customers):
    return [
        v.expect_no_stale_dates(LESSON, orders, "order_date", EARLIEST),
        v.expect_no_future_dates(LESSON, orders, "order_date", REFERENCE),
        v.expect_max_date_recent(LESSON, orders, "order_date", REFERENCE),
        v.expect_row_count_between(LESSON, orders, 150, 300),
        v.expect_max_daily_volume(LESSON, orders, "order_date", 15),
    ]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL", r.detail)
