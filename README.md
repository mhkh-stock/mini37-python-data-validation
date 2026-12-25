# Mini #37 — Python Data Validation Pack

**SAMPLE / DEMO data only.** I invented Indigo Basket (a fictional
grocery-subscription store) for this pack — a fresh fictional name,
not reused from my earlier minis. I never claim this as real client
work.

**Honest scope:** this is a **Great-Expectations-style** validation
framework built from scratch in pure Python. The Great Expectations
library is not used or imported — I borrowed the ideas (named
expectations, an expectation suite, a checkpoint runner, failing-row
quarantine, severity levels, generated data docs) and implemented
every rule myself so each one can be read end to end.

**Why I built this pack:** analysts are asked "can we trust this
data?" far more often than "can you chart it?". This pack answers
with proof: 46 named expectations over 204 SAMPLE orders carrying
52 planted defects, a checkpoint that quarantines every bad row
with its reason, and an independent checker that recomputes every
count from the raw CSVs without using the validation library.

## Business question

"Can a small, readable Python framework catch every planted defect
in 204 orders — type drift, nulls, duplicate keys, out-of-range
values, bad formats, referential orphans, stale/future dates and
broken business rules — quarantine exactly the bad rows, and prove
it with a report a stakeholder can open?"

## Headline numbers (verified, SAMPLE data)

| Measure | Value |
|---|---|
| Orders evaluated | 204 (200 clean base + 4 duplicate copies; 48 rows mutated with one planted defect each) |
| Customers (reference table) | 60 |
| Expectations in suite | 46 |
| Passed / failed | 24 passed, 22 failed (52.17% pass rate) |
| Critical expectations | 18 of 37 failed |
| Warning expectations | 4 of 9 failed |
| Suite success (all critical pass) | false — expected: the SAMPLE carries planted defects on purpose |
| Quarantined rows | 52, each with exactly one reason |
| Clean rows | 152 |
| Defects by lesson | types 6, nulls 6, uniqueness 4, range/domain 8, format 7, referential 5, freshness 6, cross-column 10 |

Every planted defect fails exactly one expectation: rules skip
null/unparseable values, so nulls are counted by Lesson 2 and type
drift by Lesson 1 instead of cascading through the suite. The
152 clean rows, run alone, pass all 46 expectations (100%) —
`src/checks.py` proves both directions.

## The 10 lessons

Each lesson is a runnable module in `src/`; `src/build.py` runs the
checkpoint and writes `outputs/<lesson>.csv`.

1. **Schema & types** — exact column list; integer/numeric/ISO-date parse checks catch type drift (`"two"`, `"PKR 1,200"`, `"10%"`).
2. **Not-null & completeness** — every required column present; `delivery_date` excluded (blank-until-delivered is legitimate).
3. **Uniqueness & primary keys** — duplicate occurrences beyond the first are unexpected (keep-first).
4. **Range & accepted values** — between/positive/in-set for quantity, discount, price, channel, status, payment, segment, city.
5. **Regex & format** — anchored patterns for order/customer IDs, email, postcode.
6. **Referential integrity** — every order customer exists in customers; reference-coverage warning.
7. **Freshness & volume** — stale/future dates vs a fixed reference date (2026-12-21), recency, row-count bounds, daily-volume peak (7 on 2026-11-20).
8. **Cross-column business rules** — money formula, delivery not before order, delivered implies delivery date.
9. **Suite & checkpoint runner** — one run, failing-row report, quarantine with combined reasons and worst severity, `suite_summary.json`.
10. **Validation report / data docs** — `validation_report.md` + standalone `validation_report.html` generated from the checkpoint run.

## How to run

```bash
pip install -r requirements.txt
python3 src/build.py    # regenerate data + outputs + report + guide + summary.json
python3 src/checks.py   # independent verification (exit 0 = pass)
python3 src/lesson_04_range_domain.py   # any single lesson also runs alone
```

Only the charts, Excel workbook and PDF guide need matplotlib +
openpyxl + reportlab (pinned); the validation framework itself is
pure Python stdlib.

## Outputs

`outputs/` holds per-lesson CSVs, `failing_rows.csv`,
`quarantine.csv`, `suite_summary.json`, the validation report
(Markdown + HTML), two charts (defects by lesson, pass rate by
lesson), an Excel workbook (`data_validation_workbook.xlsx`:
summary with live formulas, all 46 expectations, defects by lesson
with live SUMIF, quarantine, guide), the guide
(`data_validation_guide.md` + PDF) and `summary.json` — every number
above comes from that file and is checked against this README by
`src/checks.py`. `docs/validation-cheatsheet.md` is the one-page
reference. A SQLite results DB is rebuilt at
`data/indigo_basket_validation_SAMPLE.db` (gitignored).

## Honest limits

- Teaching-scale re-implementation, **not** Great Expectations: no
  datasources, profiling, distributed execution or result store
  beyond files/SQLite here. The concepts transfer; the API does not.
- Rules run over CSV rows in memory (204 rows). Production pipelines
  push the same claims into SQL/dbt tests or a real validation
  library, and sample failing rows instead of listing them all.
- Freshness is judged against a fixed reference date (2026-12-21)
  so the SAMPLE is reproducible; production uses the run date.
- Regexes are deliberately simple (email especially): format checks
  catch shape errors, not deliverability or real-world validity.
- Guard convention trade-off: skipping null/unparseable values
  keeps one defect = one failure, but a column that is *entirely*
  null would pass its type/range rules — that is exactly why the
  not-null expectations are critical severity.
- Money is whole PKR with exact integer arithmetic in the SAMPLE;
  real money rules need rounding/tolerance policy (the formula check
  already allows 0.01 tolerance).
