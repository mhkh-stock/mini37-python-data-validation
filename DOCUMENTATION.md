# Mini #37 — Documentation

SAMPLE data only (fictional Indigo Basket). Built 25 Dec 2026.
Local build; publishing is a separate step.

## Layout

- `src/validation.py` — the framework: `ExpectationResult`, severity
  levels (critical/warning), and one function per expectation type.
  Pure stdlib; the Great Expectations library is not used.
- `src/lesson_01..08_*.py` — expectation groups, each runnable alone.
- `src/lesson_09_suite_checkpoint.py` — suite assembly, checkpoint
  runner, failing-row report, quarantine, suite summary.
- `src/lesson_10_validation_report.py` — Markdown + HTML data-docs
  rendering from a checkpoint run.
- `src/generate_data.py` — deterministic SAMPLE generator (seed
  20261225): 60 customers, 200 clean orders, 48 single-defect
  mutations, 4 appended duplicate copies (204 orders total).
- `src/common.py` — paths, column lists, reference date, CSV loader
  (adds `_row`, the 1-based source-row number used in quarantine).
- `src/guide.py` — guide Markdown/PDF and the SQLite results DB.
- `src/build.py` — regenerate everything (raw data, lesson CSVs,
  quarantine, report MD/HTML, charts, workbook, guide, DB,
  `outputs/summary.json`).
- `src/checks.py` — independent verification: every expectation
  count is recomputed by hand-written rules over the raw CSVs (the
  validation library is not used for the recomputation), outputs /
  workbook / PDF / PNGs / DB / README numbers are asserted, and
  edge cases run (all-pass clean variant, empty dataset, wrong
  columns, single duplicate).
- `docs/validation-cheatsheet.md` — one-page reference.

## Data model

`customers` (60 rows, clean reference): customer_id, full_name,
email, city, segment, signup_date, loyalty_points.
`orders` (204 rows): order_id, customer_id, order_date, channel,
status, quantity, unit_price_pkr, discount_pct, total_pkr,
payment_method, customer_email, delivery_postcode, delivery_date.
Money is whole PKR; clean totals satisfy
`total = quantity * unit_price * (100 - discount) / 100` exactly.

## Planted defects (52, one per bad row)

Types 6 (quantity `"two"`/`"1.5"`, price `"PKR 1,200"`/`"free"`,
discount `"10%"`/`"ten"`); nulls 6 (customer_id ×2, order_date ×2,
total_pkr ×2); duplicate order_id 4 (appended copies, keep-first);
range/domain 8 (quantity 0/−2/999, discount 80, price −500, channel
`fax`, status `lost_in_transit`, payment `cheque`); format 7 (email
×3, order_id ×2, postcode ×2); referential orphans 5
(CUST-901…905); freshness 6 (stale ×4, future ×2 vs reference
2026-12-21); cross-column 10 (total mismatch ×5, delivery before
order ×3, delivered without delivery date ×2).

Guard convention: rules skip null/unparseable values so each defect
fails exactly one expectation (52 failing-row instances = 52
quarantined rows, each with one reason; 152 clean rows pass 46/46).

## Suite result (SAMPLE)

46 expectations: 24 passed, 22 failed (52.17%). Critical 18/37
failed, warnings 4/9 failed, suite_success false by design.

## Bugs found and fixed during the build (deep review)

1. **Future dates made freshness look healthy.** A naive
   `max(order_date)` recency check passed because of the two
   future-dated defects. Fixed: recency is judged on the newest
   date *inside* the reference window (2026-12-20), and the detail
   string reports both dates.
2. **Range defects would have cascaded into the money rule.**
   Quantity 999 / discount 80 / price −500 initially broke the
   cross-column total formula too, double-counting one defect.
   Fixed in the generator: totals are recomputed after those
   mutations so only the range expectation fails.
3. **Duplicate copies vs quarantine identity.** Duplicate order_ids
   make order_id useless as a row key, so every row carries its
   1-based source-row number (`_row`) and quarantine/failing-row
   reports key on that; uniqueness reports rows-involved in detail
   while quarantining only copies beyond the first.
