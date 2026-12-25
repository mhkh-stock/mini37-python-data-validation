"""Lesson 8 -- cross-column business rules."""
from common import load_customers, load_orders
import validation as v

LESSON = 8
TITLE = "Cross-column business rules"
CONCEPT = "money formula, date ordering, status-implies-date"


def expectations(order_columns, orders, customer_columns, customers):
    return [
        v.expect_total_matches_formula(LESSON, orders),
        v.expect_delivery_not_before_order(LESSON, orders),
        v.expect_delivered_has_delivery_date(LESSON, orders),
    ]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL")
