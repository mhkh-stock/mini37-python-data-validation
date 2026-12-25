"""Lesson 3 -- uniqueness / primary-key expectations."""
from common import load_customers, load_orders
import validation as v

LESSON = 3
TITLE = "Uniqueness & primary keys"
CONCEPT = "duplicate occurrences beyond the first are unexpected"


def expectations(order_columns, orders, customer_columns, customers):
    return [
        v.expect_column_values_to_be_unique(LESSON, orders, "order_id"),
        v.expect_column_values_to_be_unique(LESSON, customers, "customer_id"),
        v.expect_column_values_to_be_unique(LESSON, customers, "email"),
    ]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL")
