"""Lesson 1 -- schema & type expectations (type drift)."""
from common import ORDER_COLUMNS, load_customers, load_orders
import validation as v

LESSON = 1
TITLE = "Schema & type expectations"
CONCEPT = "exact column list; integer/numeric/ISO-date parse checks"


def expectations(order_columns, orders, customer_columns, customers):
    return [
        v.expect_columns_exact(LESSON, order_columns, ORDER_COLUMNS),
        v.expect_column_values_to_be_integer(LESSON, orders, "quantity"),
        v.expect_column_values_to_be_numeric(LESSON, orders, "unit_price_pkr"),
        v.expect_column_values_to_be_numeric(LESSON, orders, "discount_pct"),
        v.expect_column_values_to_be_numeric(LESSON, orders, "total_pkr"),
        v.expect_column_values_to_be_dates(LESSON, orders, "order_date"),
        v.expect_column_values_to_be_dates(LESSON, orders, "delivery_date"),
    ]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL")
