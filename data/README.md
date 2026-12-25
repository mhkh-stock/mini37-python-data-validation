# Data — Mini #37 (SAMPLE)

All data is fictional SAMPLE data for "Indigo Basket", generated
deterministically by `src/generate_data.py` (seed 20261225).
Never real client work. Regenerating reproduces identical files.
The SQLite results database
(`data/indigo_basket_validation_SAMPLE.db`) is rebuilt by
`src/build.py` and is gitignored.

| File | Rows | Notes |
|---|---|---|
| `raw/customers_SAMPLE.csv` | 60 | clean reference table (customer_id, name, email, city, segment, signup_date, loyalty_points) |
| `raw/orders_SAMPLE.csv` | 204 | 200 clean-base orders with 48 single-defect mutations + 4 appended duplicate copies |

Order columns: order_id, customer_id, order_date, channel, status,
quantity, unit_price_pkr, discount_pct, total_pkr, payment_method,
customer_email, delivery_postcode, delivery_date (blank until
delivered). Money is whole PKR; clean totals satisfy
`total = quantity * unit_price * (100 - discount) / 100` exactly.

Planted defects (52 bad rows, exactly one defect each — the suite
must quarantine exactly these): type drift 6, nulls 6, duplicate
order_id 4, range/domain 8, format 7, referential orphans 5
(CUST-901…905), freshness 6 (stale ×4, future ×2 against reference
date 2026-12-21), cross-column 10. The remaining 152 rows are clean
and pass all 46 expectations on their own.
