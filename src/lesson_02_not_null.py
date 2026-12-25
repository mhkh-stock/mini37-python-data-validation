"""Lesson 2 -- not-null / completeness expectations."""
from common import ORDER_COLUMNS, load_customers, load_orders
import validation as v

LESSON = 2
TITLE = "Not-null & completeness"
CONCEPT = "every required column present on every row"


def expectations(order_columns, orders, customer_columns, customers):
    # delivery_date is legitimately blank until delivery (Lesson 8
    # owns the delivered-implies-date rule), so it is excluded here.
    return [v.expect_column_values_to_not_be_null(LESSON, orders, col)
            for col in ORDER_COLUMNS if col != "delivery_date"]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL")
