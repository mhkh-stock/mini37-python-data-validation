"""Guide (Markdown + PDF) and SQLite results DB for Mini #37."""
import sqlite3

from common import DB_PATH, OUTPUTS
RESULT_FIELDS = ["lesson", "expectation", "severity", "expected",
                 "evaluated_rows", "unexpected_count", "result",
                 "failing_source_rows", "detail"]
QUARANTINE_FIELDS = ["source_row", "order_id", "customer_id",
                     "order_date", "status", "total_pkr",
                     "worst_severity", "reason_count", "reasons"]


def guide_markdown(head):
    defects = head["defects_by_lesson"]
    return f"""# Mini #37 Guide — Python Data Validation Pack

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

- {head['orders']} orders, {head['customers']} customers
- {head['expectations_total']} expectations:
  {head['expectations_passed']} passed, {head['expectations_failed']}
  failed ({head['expectation_pass_rate_pct']}% pass rate)
- Critical failed {head['critical_failed']}/{head['critical_total']};
  warnings failed {head['warning_failed']}/{head['warning_total']}
- {head['quarantined_rows']} quarantined rows,
  {head['clean_rows']} clean rows; every quarantined row has exactly
  one reason ({head['failing_row_instances']} failing-row instances)

## Defects by lesson

| Lesson | Failing rows |
|---|---|
| 1 schema/types | {defects['1']} |
| 2 not-null | {defects['2']} |
| 3 uniqueness | {defects['3']} |
| 4 range/domain | {defects['4']} |
| 5 format/regex | {defects['5']} |
| 6 referential | {defects['6']} |
| 7 freshness/volume | {defects['7']} |
| 8 cross-column | {defects['8']} |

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
"""


def make_guide_pdf(markdown_text):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    styles = getSampleStyleSheet()
    story = []
    for line in markdown_text.splitlines():
        line = line.strip()
        if not line or line.startswith("|---"):
            story.append(Spacer(1, 2 * mm))
            continue
        text = (line.replace("&", "&amp;").replace("<", "&lt;")
                .replace("**", "").replace("`", ""))
        if line.startswith("# "):
            story.append(Paragraph(text[2:], styles["Title"]))
        elif line.startswith("## "):
            story.append(Paragraph(text[3:], styles["Heading2"]))
        elif line.startswith("|"):
            story.append(Paragraph(text.replace("|", " · "),
                                   styles["BodyText"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + text[2:], styles["BodyText"]))
        else:
            story.append(Paragraph(text, styles["BodyText"]))
    doc = SimpleDocTemplate(str(OUTPUTS / "data_validation_guide.pdf"),
                            pagesize=A4, topMargin=16 * mm,
                            bottomMargin=16 * mm, leftMargin=18 * mm,
                            rightMargin=18 * mm,
                            title="Mini #37 — Python Data Validation Pack")
    doc.build(story)


def make_db(results, quarantine_rows):
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE expectation_results (
        lesson INTEGER, expectation TEXT, severity TEXT, expected TEXT,
        evaluated_rows INTEGER, unexpected_count INTEGER, result TEXT,
        failing_source_rows TEXT, detail TEXT)""")
    con.execute("""CREATE TABLE quarantine (
        source_row INTEGER, order_id TEXT, customer_id TEXT,
        order_date TEXT, status TEXT, total_pkr TEXT,
        worst_severity TEXT, reason_count INTEGER, reasons TEXT)""")
    for r in results:
        row = r.as_row()
        con.execute("INSERT INTO expectation_results VALUES (?,?,?,?,?,?,?,?,?)",
                    [row[f] for f in RESULT_FIELDS])
    for q in quarantine_rows:
        con.execute("INSERT INTO quarantine VALUES (?,?,?,?,?,?,?,?,?)",
                    [q[f] for f in QUARANTINE_FIELDS])
    con.commit()
    con.close()
