"""Independent verification for Mini #37.

The headline recomputation below is hand-written from the raw CSVs
(it does not call src/validation.py or the lesson modules), then
compared against the lesson CSVs, quarantine, summary.json, the
workbook, guide, report and README. The validation library itself is
only imported for the edge-case section (empty / all-pass variants).
Exit 0 = pass, nonzero = failure.
"""
import csv
import json
import re
import sqlite3
import struct
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
RAW = ROOT / "data" / "raw"

CHECKS = 0
FAILURES = []


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILURES.append(msg)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def integer(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def day(v):
    try:
        return date.fromisoformat(v)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- raw
order_cols, orders = read_csv(RAW / "orders_SAMPLE.csv")
cust_cols, customers = read_csv(RAW / "customers_SAMPLE.csv")
for i, r in enumerate(orders, 1):
    r["_row"] = i

check(len(orders) == 204, f"orders={len(orders)} != 204")
check(len(customers) == 60, f"customers={len(customers)} != 60")
check(order_cols == ["order_id", "customer_id", "order_date", "channel",
                     "status", "quantity", "unit_price_pkr",
                     "discount_pct", "total_pkr", "payment_method",
                     "customer_email", "delivery_postcode",
                     "delivery_date"], "order columns mismatch")

# ------------------------------------------- independent recomputation
# Expected unexpected counts, from the planted-defect design.
EXPECTED = {
    "expect_table_columns_to_match_ordered_list": 0,
    "expect_quantity_to_be_integer": 2,
    "expect_unit_price_pkr_to_be_numeric": 2,
    "expect_discount_pct_to_be_numeric": 2,
    "expect_total_pkr_to_be_numeric": 0,
    "expect_order_date_to_be_iso_dates": 0,
    "expect_delivery_date_to_be_iso_dates": 0,
    "expect_order_id_to_not_be_null": 0,
    "expect_customer_id_to_not_be_null": 2,
    "expect_order_date_to_not_be_null": 2,
    "expect_channel_to_not_be_null": 0,
    "expect_status_to_not_be_null": 0,
    "expect_quantity_to_not_be_null": 0,
    "expect_unit_price_pkr_to_not_be_null": 0,
    "expect_discount_pct_to_not_be_null": 0,
    "expect_total_pkr_to_not_be_null": 2,
    "expect_payment_method_to_not_be_null": 0,
    "expect_customer_email_to_not_be_null": 0,
    "expect_delivery_postcode_to_not_be_null": 0,
    "expect_order_id_to_be_unique": 4,
    "expect_customer_id_to_be_unique": 0,
    "expect_email_to_be_unique": 0,
    "expect_quantity_to_be_between_1_and_20": 3,
    "expect_discount_pct_to_be_between_0_and_50": 1,
    "expect_unit_price_pkr_to_be_positive": 1,
    "expect_channel_to_be_in_set": 1,
    "expect_status_to_be_in_set": 1,
    "expect_payment_method_to_be_in_set": 1,
    "expect_segment_to_be_in_set": 0,
    "expect_city_to_be_in_set": 0,
    "expect_loyalty_points_to_be_between_0_and_100000": 0,
    "expect_order_id_to_match_regex": 2,
    "expect_customer_id_to_match_regex": 0,
    "expect_customer_email_to_match_regex": 3,
    "expect_delivery_postcode_to_match_regex": 2,
    "expect_email_to_match_regex": 0,
    "expect_customer_id_to_exist_in_customers": 5,
    "expect_customer_id_reference_coverage_at_least_80pct": 0,
    "expect_order_date_to_not_be_stale": 4,
    "expect_order_date_to_not_be_in_future": 2,
    "expect_order_date_max_to_be_recent": 0,
    "expect_table_row_count_to_be_between": 0,
    "expect_daily_volume_to_not_exceed_15": 0,
    "expect_total_pkr_to_equal_qty_x_price_x_discount": 5,
    "expect_delivery_date_on_or_after_order_date": 3,
    "expect_delivered_orders_to_have_delivery_date": 2,
}
check(len(EXPECTED) == 46, "expected map must hold 46 expectations")

actual = {}
actual["expect_table_columns_to_match_ordered_list"] = 0
actual["expect_quantity_to_be_integer"] = sum(
    1 for r in orders if r["quantity"] and integer(r["quantity"]) is None)
for col in ("unit_price_pkr", "discount_pct", "total_pkr"):
    actual[f"expect_{col}_to_be_numeric"] = sum(
        1 for r in orders if r[col] and num(r[col]) is None)
for col in ("order_date", "delivery_date"):
    actual[f"expect_{col}_to_be_iso_dates"] = sum(
        1 for r in orders if r[col] and day(r[col]) is None)
for col in order_cols:
    if col != "delivery_date":
        actual[f"expect_{col}_to_not_be_null"] = sum(
            1 for r in orders if not r[col].strip())


def dup_beyond_first(rows, col):
    seen, dups = set(), 0
    for r in rows:
        if r[col] in seen:
            dups += 1
        seen.add(r[col])
    return dups


actual["expect_order_id_to_be_unique"] = dup_beyond_first(orders, "order_id")
actual["expect_customer_id_to_be_unique"] = dup_beyond_first(customers, "customer_id")
actual["expect_email_to_be_unique"] = dup_beyond_first(customers, "email")
actual["expect_quantity_to_be_between_1_and_20"] = sum(
    1 for r in orders if num(r["quantity"]) is not None
    and not 1 <= num(r["quantity"]) <= 20)
actual["expect_discount_pct_to_be_between_0_and_50"] = sum(
    1 for r in orders if num(r["discount_pct"]) is not None
    and not 0 <= num(r["discount_pct"]) <= 50)
actual["expect_unit_price_pkr_to_be_positive"] = sum(
    1 for r in orders if num(r["unit_price_pkr"]) is not None
    and num(r["unit_price_pkr"]) <= 0)
for col, allowed in (("channel", {"web", "mobile_app", "store"}),
                     ("status", {"delivered", "shipped", "pending",
                                 "cancelled"}),
                     ("payment_method", {"card", "cash", "bank_transfer"})):
    actual[f"expect_{col}_to_be_in_set"] = sum(
        1 for r in orders if r[col] and r[col] not in allowed)
actual["expect_segment_to_be_in_set"] = sum(
    1 for c in customers
    if c["segment"] not in {"household", "student", "office", "restaurant"})
actual["expect_city_to_be_in_set"] = sum(
    1 for c in customers if c["city"] not in {
        "Peshawar", "Lahore", "Karachi", "Islamabad", "Rawalpindi",
        "Faisalabad", "Multan", "Quetta"})
actual["expect_loyalty_points_to_be_between_0_and_100000"] = sum(
    1 for c in customers if not 0 <= int(c["loyalty_points"]) <= 100000)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
actual["expect_order_id_to_match_regex"] = sum(
    1 for r in orders if not re.match(r"^ORD-\d{5}$", r["order_id"]))
actual["expect_customer_id_to_match_regex"] = sum(
    1 for r in orders if r["customer_id"]
    and not re.match(r"^CUST-\d{3}$", r["customer_id"]))
actual["expect_customer_email_to_match_regex"] = sum(
    1 for r in orders if not EMAIL.match(r["customer_email"]))
actual["expect_delivery_postcode_to_match_regex"] = sum(
    1 for r in orders if not re.match(r"^\d{5}$", r["delivery_postcode"]))
actual["expect_email_to_match_regex"] = sum(
    1 for c in customers if not EMAIL.match(c["email"]))
cust_ids = {c["customer_id"] for c in customers}
actual["expect_customer_id_to_exist_in_customers"] = sum(
    1 for r in orders if r["customer_id"] and r["customer_id"] not in cust_ids)
used = {r["customer_id"] for r in orders} & cust_ids
actual["expect_customer_id_reference_coverage_at_least_80pct"] = (
    0 if len(used) / len(cust_ids) >= 0.8 else 1)
ref = date(2026, 12, 21)
actual["expect_order_date_to_not_be_stale"] = sum(
    1 for r in orders if day(r["order_date"])
    and day(r["order_date"]) < date(2026, 9, 22))
actual["expect_order_date_to_not_be_in_future"] = sum(
    1 for r in orders if day(r["order_date"]) and day(r["order_date"]) > ref)
in_window = [day(r["order_date"]) for r in orders
             if day(r["order_date"]) and day(r["order_date"]) <= ref]
actual["expect_order_date_max_to_be_recent"] = (
    0 if (ref - max(in_window)).days <= 7 else 1)
actual["expect_table_row_count_to_be_between"] = (
    0 if 150 <= len(orders) <= 300 else 1)
daily = Counter(day(r["order_date"]) for r in orders if day(r["order_date"]))
actual["expect_daily_volume_to_not_exceed_15"] = (
    0 if max(daily.values()) <= 15 else 1)
actual["expect_total_pkr_to_equal_qty_x_price_x_discount"] = sum(
    1 for r in orders
    if None not in (integer(r["quantity"]), num(r["unit_price_pkr"]),
                    num(r["discount_pct"]), num(r["total_pkr"]))
    and abs(num(r["total_pkr"]) - integer(r["quantity"])
            * num(r["unit_price_pkr"]) * (100 - num(r["discount_pct"])) / 100) > 0.01)
actual["expect_delivery_date_on_or_after_order_date"] = sum(
    1 for r in orders if day(r["order_date"]) and day(r["delivery_date"])
    and day(r["delivery_date"]) < day(r["order_date"]))
actual["expect_delivered_orders_to_have_delivery_date"] = sum(
    1 for r in orders if r["status"] == "delivered" and not r["delivery_date"])

for name, expected_count in EXPECTED.items():
    check(actual.get(name) == expected_count,
          f"{name}: recomputed {actual.get(name)} != planted {expected_count}")
check(sum(EXPECTED.values()) == 52, "planted defects must total 52")

# ------------------------------------------------------- lesson outputs
lesson_files = sorted(OUT.glob("lesson_0[1-8]_*.csv"))
check(len(lesson_files) == 8, f"lesson 1-8 CSVs: {len(lesson_files)}")
seen_expectations = {}
for path in lesson_files:
    _, rows = read_csv(path)
    for r in rows:
        seen_expectations[r["expectation"]] = r
        check(int(r["unexpected_count"]) == EXPECTED[r["expectation"]],
              f"{path.name}:{r['expectation']} count mismatch")
        check(r["result"] == ("pass" if int(r["unexpected_count"]) == 0
                              else "fail"),
              f"{r['expectation']} result label mismatch")
        check(r["severity"] in ("critical", "warning"),
              f"{r['expectation']} severity invalid")
check(len(seen_expectations) == 46, "46 expectations across lessons 1-8")
passed = sum(1 for r in seen_expectations.values() if r["result"] == "pass")
check(passed == 24, f"passed={passed} != 24")

_, quarantine = read_csv(OUT / "quarantine.csv")
_, lesson9 = read_csv(OUT / "lesson_09_suite_checkpoint.csv")
_, failing = read_csv(OUT / "failing_rows.csv")
check(len(quarantine) == 52, f"quarantine={len(quarantine)} != 52")
check(quarantine == lesson9, "lesson 9 CSV must equal quarantine.csv")
check(len(failing) == 52, f"failing_rows={len(failing)} != 52")
check(all(int(q["reason_count"]) == 1 for q in quarantine),
      "every quarantined row must have exactly one reason")
check(len({q["source_row"] for q in quarantine}) == 52,
      "quarantine source rows must be distinct")
check({int(q["source_row"]) for q in quarantine}
      == {int(f["source_row"]) for f in failing},
      "quarantine and failing_rows must cover the same source rows")
by_lesson = Counter(int(f["lesson"]) for f in failing)
check(dict(by_lesson) == {1: 6, 2: 6, 3: 4, 4: 8, 5: 7, 6: 5, 7: 6, 8: 10},
      f"defects by lesson {dict(by_lesson)}")

# ------------------------------------------------- clean-row deep checks
bad_rows = {int(q["source_row"]) for q in quarantine}
clean = [r for r in orders if r["_row"] not in bad_rows]
check(len(clean) == 152, f"clean={len(clean)} != 152")
for r in clean:
    expected_total = (int(r["quantity"]) * int(r["unit_price_pkr"])
                      * (100 - int(r["discount_pct"])) // 100)
    check(int(r["total_pkr"]) == expected_total,
          f"clean row {r['_row']} total formula")
    check(r["customer_id"] in cust_ids,
          f"clean row {r['_row']} referential integrity")
for c in customers:
    check(re.match(r"^CUST-\d{3}$", c["customer_id"]) is not None,
          f"customer {c['customer_id']} id format")
    check(EMAIL.match(c["email"]) is not None,
          f"customer {c['customer_id']} email format")

# ------------------------------------------------------- summary / docs
summary = json.loads((OUT / "summary.json").read_text(encoding="utf-8"))
suite = json.loads((OUT / "suite_summary.json").read_text(encoding="utf-8"))
head = summary["headline"]
check(head["orders"] == 204 and head["customers"] == 60, "headline sizes")
check(head["expectations_total"] == 46 and head["expectations_passed"] == 24
      and head["expectations_failed"] == 22, "headline expectation counts")
check(head["expectation_pass_rate_pct"] == 52.17, "headline pass rate")
check(head["critical_failed"] == 18 and head["critical_total"] == 37,
      "headline critical counts")
check(head["warning_failed"] == 4 and head["warning_total"] == 9,
      "headline warning counts")
check(head["suite_success"] is False, "suite must fail on planted defects")
check(head["quarantined_rows"] == 52 and head["clean_rows"] == 152,
      "headline quarantine/clean")
check(head["defects_by_lesson"] == {"1": 6, "2": 6, "3": 4, "4": 8,
                                    "5": 7, "6": 5, "7": 6, "8": 10},
      "headline defects by lesson")
check(suite["quarantined_rows"] == 52 and suite["clean_rows"] == 152,
      "suite_summary quarantine/clean")
check(len(summary["lessons"]) == 10, "summary must list 10 lessons")

readme = (ROOT / "README.md").read_text(encoding="utf-8")
guide = (OUT / "data_validation_guide.md").read_text(encoding="utf-8")
report_md = (OUT / "validation_report.md").read_text(encoding="utf-8")
report_html = (OUT / "validation_report.html").read_text(encoding="utf-8")
for text, label in ((readme, "README"), (guide, "guide"),
                    (report_md, "report.md"), (report_html, "report.html")):
    check("52" in text and "152" in text and "204" in text,
          f"{label} must carry headline numbers")
    check("SAMPLE" in text, f"{label} must label SAMPLE data")
check("Great Expectations library is not used" in readme
      or "library is not used" in readme, "README honest-library note")
for name in EXPECTED:
    check(name in report_md, f"report.md missing {name}")
    check(name in report_html, f"report.html missing {name}")

# ------------------------------------------------------------ artefacts
from openpyxl import load_workbook  # noqa: E402

wb = load_workbook(OUT / "data_validation_workbook.xlsx")
check(wb.sheetnames == ["Summary", "Expectations", "Defects by lesson",
                        "Quarantine", "Guide"], f"sheets {wb.sheetnames}")
ws = wb["Summary"]
check(ws["B2"].value == 204 and ws["B7"].value == 52
      and ws["B8"].value == 152, "workbook summary values")
check(str(ws["B9"].value).startswith("=COUNTIF"), "workbook pass-rate formula")
check(str(ws["B10"].value).startswith("=COUNTIFS"), "workbook critical formula")
check(str(ws["B11"].value).startswith("=SUM"), "workbook unexpected formula")
ws = wb["Expectations"]
check(ws.max_row == 47, f"workbook expectations rows {ws.max_row}")
ws = wb["Defects by lesson"]
check(str(ws["E2"].value).startswith("=SUMIF"), "workbook SUMIF formula")
check(ws["A10"].value == "Total", "workbook defects total row")
ws = wb["Quarantine"]
check(ws.max_row == 53, f"workbook quarantine rows {ws.max_row}")

pdf = (OUT / "data_validation_guide.pdf").read_bytes()
check(pdf.startswith(b"%PDF"), "guide PDF header")
check(len(pdf) > 3000, "guide PDF size")
for chart in ("chart_defects_by_lesson.png",
              "chart_pass_rate_by_lesson.png"):
    data = (OUT / chart).read_bytes()
    check(data[:8] == b"\x89PNG\r\n\x1a\n", f"{chart} PNG signature")
    width, height = struct.unpack(">II", data[16:24])
    check(width >= 800 and height >= 400, f"{chart} dimensions {width}x{height}")

db = ROOT / "data" / "indigo_basket_validation_SAMPLE.db"
if not db.exists():
    # Do not sqlite3.connect() a missing path: that creates an empty
    # file and then crashes on the first query. Fail cleanly instead.
    check(False, "DB missing — run `python3 src/build.py` first "
                 "(see README How to run), then re-run checks")
else:
    con = sqlite3.connect(db)
    check(con.execute("SELECT COUNT(*) FROM expectation_results").fetchone()[0] == 46,
          "DB expectation rows")
    check(con.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0] == 52,
          "DB quarantine rows")
    check(con.execute("SELECT SUM(unexpected_count) FROM expectation_results")
          .fetchone()[0] == 52, "DB unexpected total")
    con.close()

licence = (ROOT / "LICENSE").read_bytes()
check(len(licence) == 270, f"LICENSE bytes {len(licence)} != 270")
check(b"All Rights Reserved" in licence, "LICENSE text")
check((ROOT / ".gitignore").exists(), ".gitignore present")
check("great_expectations" not in
      (ROOT / "src" / "validation.py").read_text(encoding="utf-8"),
      "validation.py must not import Great Expectations")

# ------------------------------------------------------------ edge cases
sys.path.insert(0, str(ROOT / "src"))
from common import ORDER_COLUMNS, load_customers, load_orders  # noqa: E402
import lesson_09_suite_checkpoint as checkpoint_mod  # noqa: E402

oc, all_orders = load_orders()
cc, all_customers = load_customers()

# All-pass variant: the 152 clean rows must pass every expectation.
clean_variant = [r for r in all_orders if r["_row"] not in bad_rows]
run = checkpoint_mod.checkpoint(oc, clean_variant, cc, all_customers)
check(run["summary"]["expectations_passed"] == 46, "all-pass variant 46/46")
check(run["summary"]["suite_success"] is True, "all-pass suite success")
check(run["summary"]["quarantined_rows"] == 0, "all-pass quarantine empty")

# Empty dataset: no crash; the 3 warning-level table checks fail.
run = checkpoint_mod.checkpoint(oc, [], cc, [])
check(run["summary"]["orders_evaluated"] == 0, "empty orders evaluated")
check(run["summary"]["warning_failed"] == 3, "empty warning failures")
check(run["summary"]["quarantined_rows"] == 0, "empty quarantine")

# Wrong columns on an empty dataset fail the schema expectation.
run = checkpoint_mod.checkpoint(["order_id"], [], cc, [])
schema = run["results"][0]
check(not schema.passed, "wrong columns must fail schema expectation")

# Single duplicated row: uniqueness catches exactly the copy.
one = [dict(clean_variant[0]), dict(clean_variant[0])]
one[1]["_row"] = 9999
run = checkpoint_mod.checkpoint(oc, one, cc, all_customers)
uniq = [r for r in run["results"]
        if r.name == "expect_order_id_to_be_unique"][0]
check(uniq.unexpected_count == 1 and uniq.failing_rows == [9999],
      "duplicate copy caught exactly once")

print(f"checks run: {CHECKS}")
if FAILURES:
    print(f"FAILURES ({len(FAILURES)}):")
    for failure in FAILURES[:30]:
        print(" -", failure)
    sys.exit(1)
print("ALL CHECKS PASSED")
