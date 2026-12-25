"""Lesson 4 -- range & accepted-domain expectations."""
from common import load_customers, load_orders
import validation as v

LESSON = 4
TITLE = "Range & accepted values"
CONCEPT = "between / positive / in-set domain checks"


def expectations(order_columns, orders, customer_columns, customers):
    return [
        v.expect_column_values_to_be_between(LESSON, orders, "quantity", 1, 20),
        v.expect_column_values_to_be_between(LESSON, orders, "discount_pct", 0, 50),
        v.expect_column_values_to_be_positive(LESSON, orders, "unit_price_pkr"),
        v.expect_column_values_to_be_in_set(
            LESSON, orders, "channel", {"web", "mobile_app", "store"}),
        v.expect_column_values_to_be_in_set(
            LESSON, orders, "status",
            {"delivered", "shipped", "pending", "cancelled"}),
        v.expect_column_values_to_be_in_set(
            LESSON, orders, "payment_method",
            {"card", "cash", "bank_transfer"}),
        v.expect_column_values_to_be_in_set(
            LESSON, customers, "segment",
            {"household", "student", "office", "restaurant"}),
        v.expect_column_values_to_be_in_set(
            LESSON, customers, "city",
            {"Peshawar", "Lahore", "Karachi", "Islamabad", "Rawalpindi",
             "Faisalabad", "Multan", "Quetta"}),
        # loyalty_points >= 0 expressed as a between check
        v.expect_column_values_to_be_between(
            LESSON, customers, "loyalty_points", 0, 100000),
    ]


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    for r in expectations(oc, orders, cc, customers):
        print(r.name, r.unexpected_count, "pass" if r.passed else "FAIL")
