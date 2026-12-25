# Data Validation Cheatsheet — Mini #37 (SAMPLE)

Great-Expectations-style concepts, implemented from scratch in
`src/validation.py` (the Great Expectations library is not used).

## Core vocabulary

| Term | Meaning here |
|---|---|
| Expectation | One named, testable claim: `expect_quantity_to_be_between_1_and_20` |
| Unexpected | A row that breaks the claim (failing row) |
| Suite | The ordered list of all 46 expectations (Lessons 1–8) |
| Checkpoint | One suite run → results + failing rows + quarantine + summary |
| Quarantine | One row per bad source row, reasons combined, worst severity kept |
| Severity | `critical` fails the checkpoint; `warning` is reported only |
| Data docs | The run rendered as Markdown/HTML (`validation_report.*`) |

## Expectation families in this pack

| Lesson | Family | Example |
|---|---|---|
| 1 | schema/types | columns exact; integer/numeric/ISO-date parses |
| 2 | completeness | `expect_<col>_to_not_be_null` |
| 3 | uniqueness | duplicates beyond first are unexpected (keep-first) |
| 4 | range/domain | between, positive, in-set |
| 5 | format | anchored regex for IDs, email, postcode |
| 6 | referential | FK exists in reference table; coverage warning |
| 7 | freshness/volume | stale/future, recency, row-count, daily peak |
| 8 | cross-column | money formula, date ordering, status-implies-date |
| 9 | suite/checkpoint | quarantine + `suite_summary.json` |
| 10 | report | Markdown + HTML data docs |

## Rules of thumb used

- **Guard convention:** skip null/unparseable values in downstream
  rules; nulls and type drift have their own critical expectations.
  One defect should fail one expectation, not cascade.
- **Key failing rows by source line**, not by business key — the key
  itself may be duplicated or malformed.
- **Freshness needs a reference date** and must ignore future-dated
  rows when judging recency, or bad data makes stale data look fresh.
- **Warnings for judgement calls** (freshness, format cosmetics,
  coverage), **critical for trust-breakers** (keys, money, FKs).
- **Prove both directions:** the dirty SAMPLE fails 22/46; the
  152 clean rows alone pass 46/46. A suite that only ever fails
  (or only ever passes) proves nothing.
