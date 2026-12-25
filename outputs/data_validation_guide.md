# Mini #37 Guide — Python Data Validation Pack

SAMPLE data only: Indigo Basket is a fictional grocery-subscription
store invented for this pack. The framework is
**Great-Expectations-style, built from scratch in pure Python** —
the Great Expectations library is not used or imported.

## The idea in one page

An *expectation* is a named, testable claim about data
(`expect_quantity_to_be_between_1_and_20`). An *expectation suite*
is the ordered list of claims. A *checkpoint* runs the suite once
and produces per-expectation results, a failing-row report, a
quarantine table and a pass/fail summary. *Data docs* render that
run as Markdown/HTML a stakeholder can read without running code.
Severity splits the suite: a failed **critical** expectation fails
the checkpoint; **warnings** are reported but do not block.

Guard convention: rules skip null/unparseable values. Nulls belong
to Lesson 2, type drift to Lesson 1 — so one defect fails exactly
one expectation instead of cascading through the suite.

## Headline numbers (SAMPLE)

- 204 orders, 60 customers
- 46 expectations:
  24 passed, 22
  failed (52.17% pass rate)
- Critical failed 18/37;
  warnings failed 4/9
- 52 quarantined rows,
  152 clean rows; every quarantined row has exactly
  one reason (52 failing-row instances)

## Defects by lesson

| Lesson | Failing rows |
|---|---|
| 1 schema/types | 6 |
| 2 not-null | 6 |
| 3 uniqueness | 4 |
| 4 range/domain | 8 |
| 5 format/regex | 7 |
| 6 referential | 5 |
| 7 freshness/volume | 6 |
| 8 cross-column | 10 |

## The 10 lessons

1. **Schema & types** — exact column list; integer/numeric/ISO-date
   parse checks catch type drift (`"two"`, `"PKR 1,200"`, `"10%"`).
2. **Not-null** — completeness per required column; `delivery_date`
   is excluded because blank-until-delivered is legitimate.
3. **Uniqueness** — duplicate occurrences beyond the first are
   unexpected (keep-first); rows involved are reported in detail.
4. **Range & domain** — between/positive/in-set checks for quantity,
   discount, price, channel, status, payment, segment, city.
5. **Format/regex** — anchored patterns for order/customer IDs,
   email and postcode.
6. **Referential integrity** — every order customer must exist in
   customers; a coverage warning watches unused reference keys.
7. **Freshness & volume** — stale/future dates against a fixed
   reference date (2026-12-21), recency of the newest in-window
   date, row-count bounds, daily-volume peak.
8. **Cross-column rules** — money formula, delivery not before
   order, delivered implies a delivery date.
9. **Suite & checkpoint** — one run, failing-row report, quarantine
   with combined reasons and worst severity, suite summary JSON.
10. **Report / data docs** — Markdown + HTML report generated from
    the checkpoint run.

## Honest limits

- This is a teaching-scale re-implementation, not Great
  Expectations: no datasources, no profiling, no distributed
  execution, no result store beyond files/SQLite here.
- Rules run over CSV rows in memory; production pipelines push the
  same claims into SQL/dbt tests or a real validation library.
- Freshness is judged against a fixed reference date so the SAMPLE
  is reproducible; production uses the run date.
- Regexes are deliberately simple (email especially) — format
  checks catch shape errors, not deliverability.
