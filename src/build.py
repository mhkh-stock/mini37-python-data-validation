"""Rebuild everything for Mini #37: SAMPLE data, lesson outputs,
checkpoint quarantine, validation report (MD/HTML), charts, Excel
workbook, guide (MD/PDF), SQLite results DB and summary.json."""
import json
import sqlite3
from collections import Counter

import generate_data
import lesson_09_suite_checkpoint as checkpoint_mod
import lesson_10_validation_report as report_mod
from guide import guide_markdown, make_db, make_guide_pdf
from common import (DB_PATH, OUTPUTS, load_customers, load_orders,
                    write_csv)

LESSON_FILES = {
    1: "lesson_01_schema_types", 2: "lesson_02_not_null",
    3: "lesson_03_uniqueness", 4: "lesson_04_range_domain",
    5: "lesson_05_format_regex", 6: "lesson_06_referential",
    7: "lesson_07_freshness_volume", 8: "lesson_08_cross_column",
    9: "lesson_09_suite_checkpoint", 10: "lesson_10_validation_report",
}
RESULT_FIELDS = ["lesson", "expectation", "severity", "expected",
                 "evaluated_rows", "unexpected_count", "result",
                 "failing_source_rows", "detail"]
QUARANTINE_FIELDS = ["source_row", "order_id", "customer_id",
                     "order_date", "status", "total_pkr",
                     "worst_severity", "reason_count", "reasons"]


def headline(results, summary, orders, customers):
    by_lesson = Counter()
    for r in results:
        by_lesson[r.lesson] += r.unexpected_count
    return {
        "business": "Indigo Basket (fictional, SAMPLE)",
        "orders": len(orders),
        "customers": len(customers),
        "expectations_total": summary["expectations_total"],
        "expectations_passed": summary["expectations_passed"],
        "expectations_failed": summary["expectations_failed"],
        "expectation_pass_rate_pct": summary["expectation_pass_rate_pct"],
        "critical_failed": summary["critical_failed"],
        "critical_total": summary["critical_total"],
        "warning_failed": summary["warning_failed"],
        "warning_total": summary["warning_total"],
        "suite_success": summary["suite_success"],
        "quarantined_rows": summary["quarantined_rows"],
        "clean_rows": summary["clean_rows"],
        "failing_row_instances": summary["failing_row_instances"],
        "defects_by_lesson": {str(k): by_lesson.get(k, 0)
                              for k in range(1, 9)},
        "lessons": 10,
    }


def make_charts(results, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    defects = [sum(r.unexpected_count for r in results if r.lesson == n)
               for n in range(1, 9)]
    labels = ["1 types", "2 nulls", "3 unique", "4 range",
              "5 format", "6 ref.", "7 fresh", "8 cross"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(labels, defects, color="#4c6ef5")
    ax.set_ylabel("failing rows")
    ax.set_title("Planted defects caught, by lesson (SAMPLE)")
    for i, v in enumerate(defects):
        ax.text(i, v + 0.15, str(v), ha="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUTPUTS / "chart_defects_by_lesson.png", dpi=150)
    plt.close(fig)

    lessons = list(range(1, 9))
    pass_rates = []
    for n in lessons:
        group = [r for r in results if r.lesson == n]
        pass_rates.append(100 * sum(r.passed for r in group) / len(group))
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar([str(n) for n in lessons], pass_rates, color="#2f9e44")
    ax.axhline(summary["expectation_pass_rate_pct"], color="#e03131",
               linestyle="--",
               label=f"suite {summary['expectation_pass_rate_pct']}%")
    ax.set_xlabel("lesson"); ax.set_ylabel("expectations passed (%)")
    ax.set_ylim(0, 115); ax.legend()
    ax.set_title("Expectation pass rate by lesson (SAMPLE)")
    fig.tight_layout()
    fig.savefig(OUTPUTS / "chart_pass_rate_by_lesson.png", dpi=150)
    plt.close(fig)


def make_workbook(results, summary, quarantine_rows, head):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    bold = Font(bold=True)
    fail_fill = PatternFill("solid", fgColor="FDECEC")
    pass_fill = PatternFill("solid", fgColor="EEF7EE")

    ws = wb.active
    ws.title = "Summary"
    ws.append(["Mini #37 — Python Data Validation Pack (SAMPLE)"])
    ws["A1"].font = Font(bold=True, size=14)
    rows = [
        ("Orders evaluated", head["orders"]),
        ("Customers", head["customers"]),
        ("Expectations total", head["expectations_total"]),
        ("Expectations passed", head["expectations_passed"]),
        ("Expectations failed", head["expectations_failed"]),
        ("Quarantined rows", head["quarantined_rows"]),
        ("Clean rows", head["clean_rows"]),
    ]
    for label, value in rows:
        ws.append([label, value])
    # Live formulas over the Expectations sheet. COUNTIF/SUMIF/COUNTA
    # are pre-2007 functions; COUNTIFS is Excel 2007 and stored plain.
    n = len(results)
    ws.append(["Pass rate (live formula)",
               f"=COUNTIF(Expectations!G2:G{n + 1},\"pass\")/"
               f"COUNTA(Expectations!G2:G{n + 1})"])
    ws["B9"].number_format = "0.00%"
    ws.append(["Critical failed (live formula)",
               f"=COUNTIFS(Expectations!C2:C{n + 1},\"critical\","
               f"Expectations!G2:G{n + 1},\"fail\")"])
    ws.append(["Total unexpected rows (live formula)",
               f"=SUM(Expectations!F2:F{n + 1})"])
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 18

    ws = wb.create_sheet("Expectations")
    ws.append(RESULT_FIELDS)
    for cell in ws[1]:
        cell.font = bold
    for r in results:
        row = r.as_row()
        ws.append([row[f] for f in RESULT_FIELDS])
        fill = pass_fill if r.passed else fail_fill
        for cell in ws[ws.max_row]:
            cell.fill = fill
    for i, width in enumerate([8, 52, 11, 44, 14, 16, 9, 30, 40], 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"

    ws = wb.create_sheet("Defects by lesson")
    ws.append(["Lesson", "Expectations", "Passed", "Failed",
               "Failing rows (live SUMIF)"])
    for cell in ws[1]:
        cell.font = bold
    for lesson in range(1, 9):
        group = [r for r in results if r.lesson == lesson]
        ws.append([lesson, len(group),
                   sum(r.passed for r in group),
                   sum(not r.passed for r in group),
                   f"=SUMIF(Expectations!A2:A{n + 1},A{lesson + 1},"
                   f"Expectations!F2:F{n + 1})"])
    ws.append(["Total", "=SUM(B2:B9)", "=SUM(C2:C9)", "=SUM(D2:D9)",
               "=SUM(E2:E9)"])
    for cell in ws[10]:
        cell.font = bold
    for i, width in enumerate([10, 16, 10, 10, 26], 1):
        ws.column_dimensions[get_column_letter(i)].width = width

    ws = wb.create_sheet("Quarantine")
    ws.append(QUARANTINE_FIELDS)
    for cell in ws[1]:
        cell.font = bold
    for q in quarantine_rows:
        ws.append([q[f] for f in QUARANTINE_FIELDS])
    for i, width in enumerate([12, 14, 14, 13, 12, 12, 15, 13, 70], 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"

    ws = wb.create_sheet("Guide")
    guide_lines = [
        "Mini #37 — Python Data Validation Pack (SAMPLE data only)",
        "",
        "Great-Expectations-STYLE framework built from scratch in pure",
        "Python. The Great Expectations library is NOT used.",
        "",
        "Sheets: Summary (live formulas), Expectations (all rules),",
        "Defects by lesson (live SUMIF), Quarantine (failing rows).",
        "",
        "Rebuild: python3 src/build.py   Verify: python3 src/checks.py",
    ]
    for line in guide_lines:
        ws.append([line])
    ws.column_dimensions["A"].width = 72
    wb.save(OUTPUTS / "data_validation_workbook.xlsx")


def main():
    generate_data.main()
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    order_columns, orders = load_orders()
    customer_columns, customers = load_customers()
    run = checkpoint_mod.checkpoint(order_columns, orders,
                                    customer_columns, customers)
    results, summary = run["results"], run["summary"]
    quarantine_rows = run["quarantine"]
    head = headline(results, summary, orders, customers)

    lesson_meta = {}
    for module in checkpoint_mod.LESSON_MODULES:
        lesson_meta[module.LESSON] = (module.TITLE, module.CONCEPT)
    lesson_meta[9] = (checkpoint_mod.TITLE, checkpoint_mod.CONCEPT)
    lesson_meta[10] = (report_mod.TITLE, report_mod.CONCEPT)

    lessons_summary = {}
    for lesson in range(1, 9):
        rows = [r.as_row() for r in results if r.lesson == lesson]
        write_csv(OUTPUTS / f"{LESSON_FILES[lesson]}.csv",
                  RESULT_FIELDS, rows)
        lessons_summary[LESSON_FILES[lesson]] = {
            "title": lesson_meta[lesson][0],
            "concept": lesson_meta[lesson][1],
            "expectations": len(rows),
            "passed": sum(1 for r in rows if r["result"] == "pass"),
            "failing_rows": sum(r["unexpected_count"] for r in rows),
        }
    write_csv(OUTPUTS / f"{LESSON_FILES[9]}.csv",
              QUARANTINE_FIELDS, quarantine_rows)
    lessons_summary[LESSON_FILES[9]] = {
        "title": lesson_meta[9][0], "concept": lesson_meta[9][1],
        "expectations": summary["expectations_total"],
        "passed": summary["expectations_passed"],
        "failing_rows": summary["quarantined_rows"],
    }
    report_index = [{
        "artefact": "validation_report.md", "format": "markdown",
        "expectations": summary["expectations_total"],
        "quarantined_rows": summary["quarantined_rows"],
    }, {
        "artefact": "validation_report.html", "format": "html",
        "expectations": summary["expectations_total"],
        "quarantined_rows": summary["quarantined_rows"],
    }]
    write_csv(OUTPUTS / f"{LESSON_FILES[10]}.csv",
              ["artefact", "format", "expectations", "quarantined_rows"],
              report_index)
    lessons_summary[LESSON_FILES[10]] = {
        "title": lesson_meta[10][0], "concept": lesson_meta[10][1],
        "expectations": summary["expectations_total"],
        "passed": summary["expectations_passed"],
        "failing_rows": summary["quarantined_rows"],
    }

    write_csv(OUTPUTS / "failing_rows.csv",
              ["source_row", "order_id", "lesson", "expectation",
               "severity"], run["failing_rows"])
    write_csv(OUTPUTS / "quarantine.csv", QUARANTINE_FIELDS,
              quarantine_rows)
    (OUTPUTS / "suite_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (OUTPUTS / "validation_report.md").write_text(
        report_mod.render_markdown(results, summary, quarantine_rows,
                                   head), encoding="utf-8")
    (OUTPUTS / "validation_report.html").write_text(
        report_mod.render_html(results, summary, quarantine_rows, head),
        encoding="utf-8")

    guide = guide_markdown(head)
    (OUTPUTS / "data_validation_guide.md").write_text(guide,
                                                     encoding="utf-8")
    make_guide_pdf(guide)
    make_charts(results, summary)
    make_workbook(results, summary, quarantine_rows, head)
    make_db(results, quarantine_rows)

    summary_doc = {
        "headline": head,
        "suite": summary,
        "lessons": lessons_summary,
        "raw_row_counts": {
            "orders_SAMPLE.csv": len(orders),
            "customers_SAMPLE.csv": len(customers),
        },
    }
    (OUTPUTS / "summary.json").write_text(
        json.dumps(summary_doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(head, indent=2))


if __name__ == "__main__":
    main()
