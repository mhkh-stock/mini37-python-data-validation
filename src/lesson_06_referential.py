"""Lesson 6 -- referential integrity against the customers table."""
from common import load_customers, load_orders
import validation as v

LESSON = 6
TITLE = "Referential integrity"
CONCEPT = "every order customer exists; reference coverage warning"


def expectations(order_columns, orders, customer_columns, customers):
    customer_ids = {c["customer_id"] for c in customers}
    return [
        v.expect_column_values_to_be_in_reference(
            LESSON, orders, "customer_id", customer_ids, "customers"),
        v.expect_reference_coverage(
            LESSON, orders, "customer_id", customer_ids, 80),
    ]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL", r.detail)
