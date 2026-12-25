"""Lesson 5 -- regex / format expectations."""
from common import load_customers, load_orders
import validation as v

LESSON = 5
TITLE = "Regex & format checks"
CONCEPT = "anchored patterns for IDs, email and postcode"

EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def expectations(order_columns, orders, customer_columns, customers):
    return [
        v.expect_column_values_to_match_regex(
            LESSON, orders, "order_id", r"^ORD-\d{5}$"),
        v.expect_column_values_to_match_regex(
            LESSON, orders, "customer_id", r"^CUST-\d{3}$"),
        v.expect_column_values_to_match_regex(
            LESSON, orders, "customer_email", EMAIL, severity=v.WARNING),
        v.expect_column_values_to_match_regex(
            LESSON, orders, "delivery_postcode", r"^\d{5}$",
            severity=v.WARNING),
        v.expect_column_values_to_match_regex(
            LESSON, customers, "email", EMAIL, severity=v.WARNING),
    ]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL")
