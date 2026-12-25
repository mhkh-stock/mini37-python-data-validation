"""Lesson 9 -- expectation suite + checkpoint runner with quarantine.

The suite is the ordered list of all Lesson 1-8 expectations. A
checkpoint run executes the suite once and produces: per-expectation
results, a failing-row report (one row per expectation x bad row),
a quarantine table (one row per bad source row, reasons combined),
and a pass/fail summary. Suite success = every critical expectation
passes; warnings are reported but do not fail the checkpoint.
"""
import lesson_01_schema_types as l1
import lesson_02_not_null as l2
import lesson_03_uniqueness as l3
import lesson_04_range_domain as l4
import lesson_05_format_regex as l5
import lesson_06_referential as l6
import lesson_07_freshness_volume as l7
import lesson_08_cross_column as l8
from common import load_customers, load_orders
import validation as v

LESSON = 9
TITLE = "Expectation suite & checkpoint runner"
CONCEPT = "run all expectations once; quarantine failing rows with reasons"
LESSON_MODULES = [l1, l2, l3, l4, l5, l6, l7, l8]


def run_suite(order_columns, orders, customer_columns, customers):
    results = []
    for module in LESSON_MODULES:
        results.extend(module.expectations(
            order_columns, orders, customer_columns, customers))
    return results


def failing_row_report(results, orders):
    by_row = {r["_row"]: r for r in orders}
    report = []
    for result in results:
        for row_no in result.failing_rows:
            if row_no == 0:
                continue  # table-level result, no single source row
            src = by_row.get(row_no, {})
            report.append({
                "source_row": row_no,
                "order_id": src.get("order_id", ""),
                "lesson": result.lesson,
                "expectation": result.name,
                "severity": result.severity,
            })
    return sorted(report, key=lambda x: (x["source_row"], x["lesson"]))


def quarantine(results, orders):
    """One row per bad source row; reasons combined, worst severity kept."""
    reasons, severities = {}, {}
    for result in results:
        for row_no in result.failing_rows:
            if row_no == 0:
                continue
            reasons.setdefault(row_no, []).append(result.name)
            if result.severity == v.CRITICAL:
                severities[row_no] = v.CRITICAL
            else:
                severities.setdefault(row_no, v.WARNING)
    by_row = {r["_row"]: r for r in orders}
    rows = []
    for row_no in sorted(reasons):
        src = by_row[row_no]
        rows.append({
            "source_row": row_no,
            "order_id": src.get("order_id", ""),
            "customer_id": src.get("customer_id", ""),
            "order_date": src.get("order_date", ""),
            "status": src.get("status", ""),
            "total_pkr": src.get("total_pkr", ""),
            "worst_severity": severities[row_no],
            "reason_count": len(reasons[row_no]),
            "reasons": "; ".join(reasons[row_no]),
        })
    return rows


def suite_summary(results, orders, quarantine_rows):
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    critical = [r for r in results if r.severity == v.CRITICAL]
    warning = [r for r in results if r.severity == v.WARNING]
    return {
        "expectations_total": total,
        "expectations_passed": passed,
        "expectations_failed": total - passed,
        "expectation_pass_rate_pct": round(100 * passed / total, 2) if total else 0,
        "critical_total": len(critical),
        "critical_failed": sum(1 for r in critical if not r.passed),
        "warning_total": len(warning),
        "warning_failed": sum(1 for r in warning if not r.passed),
        "suite_success": all(r.passed for r in critical),
        "orders_evaluated": len(orders),
        "quarantined_rows": len(quarantine_rows),
        "clean_rows": len(orders) - len(quarantine_rows),
        "failing_row_instances": sum(r.unexpected_count for r in results),
    }


def checkpoint(order_columns, orders, customer_columns, customers):
    results = run_suite(order_columns, orders, customer_columns, customers)
    bad = quarantine(results, orders)
    return {
        "results": results,
        "failing_rows": failing_row_report(results, orders),
        "quarantine": bad,
        "summary": suite_summary(results, orders, bad),
    }


if __name__ == "__main__":
    oc, orders = load_orders(); cc, customers = load_customers()
    run = checkpoint(oc, orders, cc, customers)
    print(run["summary"])
