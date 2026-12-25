"""A Great-Expectations-STYLE validation framework, built from scratch.

Honest scope: this is NOT the Great Expectations library and does not
import it. It borrows the *ideas* -- named expectations, an expectation
suite, a checkpoint run, failing-row (unexpected) output, severity
levels and generated data-docs -- implemented in pure Python stdlib
so every rule can be read end to end.

Guard convention (applies everywhere): a rule skips values that are
null or unparseable for its type. Nulls are owned by the not-null
expectations, unparseable values by the schema/type expectations, so
one planted defect fails exactly one expectation instead of cascading.
"""
import re
from dataclasses import dataclass, field
from datetime import date

CRITICAL = "critical"
WARNING = "warning"


@dataclass
class ExpectationResult:
    lesson: int
    name: str
    severity: str
    expected: str
    evaluated_rows: int
    failing_rows: list = field(default_factory=list)  # source _row numbers
    detail: str = ""

    @property
    def unexpected_count(self):
        return len(self.failing_rows)

    @property
    def passed(self):
        return self.unexpected_count == 0

    def as_row(self):
        return {
            "lesson": self.lesson,
            "expectation": self.name,
            "severity": self.severity,
            "expected": self.expected,
            "evaluated_rows": self.evaluated_rows,
            "unexpected_count": self.unexpected_count,
            "result": "pass" if self.passed else "fail",
            "failing_source_rows": ";".join(str(r) for r in self.failing_rows),
            "detail": self.detail,
        }


def is_null(value):
    return value is None or str(value).strip() == ""


def parse_int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def parse_number(value):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def parse_date(value):
    try:
        return date.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        return None


def _result(lesson, name, severity, expected, rows, failing, detail=""):
    return ExpectationResult(lesson, name, severity, expected,
                             len(rows), failing, detail)


# --- Lesson 1: schema / type -------------------------------------------
def expect_columns_exact(lesson, actual_columns, expected_columns):
    ok = list(actual_columns) == list(expected_columns)
    return ExpectationResult(
        lesson, "expect_table_columns_to_match_ordered_list", CRITICAL,
        ",".join(expected_columns), 0, [] if ok else [0],
        f"actual columns: {','.join(actual_columns)}")


def expect_column_values_to_be_integer(lesson, rows, column):
    failing = [r["_row"] for r in rows
               if not is_null(r.get(column)) and parse_int(r.get(column)) is None]
    return _result(lesson, f"expect_{column}_to_be_integer", CRITICAL,
                   "every non-null value parses as an integer", rows, failing)


def expect_column_values_to_be_numeric(lesson, rows, column):
    failing = [r["_row"] for r in rows
               if not is_null(r.get(column))
               and parse_number(r.get(column)) is None]
    return _result(lesson, f"expect_{column}_to_be_numeric", CRITICAL,
                   "every non-null value parses as a number", rows, failing)


def expect_column_values_to_be_dates(lesson, rows, column):
    failing = [r["_row"] for r in rows
               if not is_null(r.get(column)) and parse_date(r.get(column)) is None]
    return _result(lesson, f"expect_{column}_to_be_iso_dates", CRITICAL,
                   "every non-null value is an ISO date (YYYY-MM-DD)",
                   rows, failing)


# --- Lesson 2: completeness --------------------------------------------
def expect_column_values_to_not_be_null(lesson, rows, column,
                                        severity=CRITICAL):
    failing = [r["_row"] for r in rows if is_null(r.get(column))]
    return _result(lesson, f"expect_{column}_to_not_be_null", severity,
                   "no null/blank values", rows, failing)


# --- Lesson 3: uniqueness ----------------------------------------------
def expect_column_values_to_be_unique(lesson, rows, column):
    """Unexpected = duplicate occurrences beyond the first (keep-first)."""
    seen, failing, involved = set(), [], set()
    for r in rows:
        value = r.get(column)
        if is_null(value):
            continue
        if value in seen:
            failing.append(r["_row"])
            involved.add(value)
        seen.add(value)
    detail = (f"{len(involved)} duplicated value(s); "
              f"{len(failing) + len(involved)} rows involved, "
              f"first occurrence kept")
    return _result(lesson, f"expect_{column}_to_be_unique", CRITICAL,
                   "no duplicate values (keep first occurrence)",
                   rows, failing, detail)


# --- Lesson 4: range / domain ------------------------------------------
def expect_column_values_to_be_between(lesson, rows, column, lo, hi):
    failing = []
    for r in rows:
        v = parse_number(r.get(column))
        if v is not None and not (lo <= v <= hi):
            failing.append(r["_row"])
    return _result(lesson, f"expect_{column}_to_be_between_{lo}_and_{hi}",
                   CRITICAL, f"{lo} <= {column} <= {hi}", rows, failing)


def expect_column_values_to_be_positive(lesson, rows, column):
    failing = [r["_row"] for r in rows
               if parse_number(r.get(column)) is not None
               and parse_number(r.get(column)) <= 0]
    return _result(lesson, f"expect_{column}_to_be_positive", CRITICAL,
                   f"{column} > 0", rows, failing)


def expect_column_values_to_be_in_set(lesson, rows, column, allowed,
                                      severity=CRITICAL):
    failing = [r["_row"] for r in rows
               if not is_null(r.get(column)) and r.get(column) not in allowed]
    return _result(lesson, f"expect_{column}_to_be_in_set", severity,
                   "one of: " + ", ".join(sorted(allowed)), rows, failing)


# --- Lesson 5: format / regex ------------------------------------------
def expect_column_values_to_match_regex(lesson, rows, column, pattern,
                                        severity=CRITICAL):
    rx = re.compile(pattern)
    failing = [r["_row"] for r in rows
               if not is_null(r.get(column)) and not rx.match(str(r.get(column)))]
    return _result(lesson, f"expect_{column}_to_match_regex", severity,
                   f"matches {pattern}", rows, failing)


# --- Lesson 6: referential integrity -----------------------------------
def expect_column_values_to_be_in_reference(lesson, rows, column,
                                            reference_values, reference_name):
    failing = [r["_row"] for r in rows
               if not is_null(r.get(column))
               and r.get(column) not in reference_values]
    return _result(lesson, f"expect_{column}_to_exist_in_{reference_name}",
                   CRITICAL, f"every {column} exists in {reference_name}",
                   rows, failing)


def expect_reference_coverage(lesson, rows, column, reference_values,
                              min_pct):
    """Warning-level: share of reference keys used at least once."""
    used = {r.get(column) for r in rows if not is_null(r.get(column))}
    covered = len(used & reference_values)
    pct = round(100 * covered / len(reference_values), 2) if reference_values else 0
    failing = [] if pct >= min_pct else [0]
    return ExpectationResult(
        lesson, f"expect_{column}_reference_coverage_at_least_{min_pct}pct",
        WARNING, f">= {min_pct}% of reference keys appear",
        len(reference_values), failing,
        f"{covered}/{len(reference_values)} keys used ({pct}%)")


# --- Lesson 7: freshness / volume --------------------------------------
def expect_no_stale_dates(lesson, rows, column, earliest):
    failing = [r["_row"] for r in rows
               if parse_date(r.get(column)) is not None
               and parse_date(r.get(column)) < earliest]
    return _result(lesson, f"expect_{column}_to_not_be_stale", WARNING,
                   f"{column} >= {earliest.isoformat()}", rows, failing)


def expect_no_future_dates(lesson, rows, column, latest):
    failing = [r["_row"] for r in rows
               if parse_date(r.get(column)) is not None
               and parse_date(r.get(column)) > latest]
    return _result(lesson, f"expect_{column}_to_not_be_in_future", WARNING,
                   f"{column} <= {latest.isoformat()}", rows, failing)


def expect_max_date_recent(lesson, rows, column, not_before):
    dates = [parse_date(r.get(column)) for r in rows]
    dates = [d for d in dates if d is not None]
    latest = max(dates) if dates else None
    # Judge recency on dates up to the reference window: a future-dated
    # defect must not make a stale dataset look fresh.
    in_window = [d for d in dates if d <= not_before]
    freshest = max(in_window) if in_window else None
    ok = freshest is not None and (not_before - freshest).days <= 7
    return ExpectationResult(
        lesson, f"expect_{column}_max_to_be_recent", WARNING,
        f"newest in-window {column} within 7 days of "
        f"{not_before.isoformat()}", len(rows), [] if ok else [0],
        f"newest in-window date: {freshest}, overall max: {latest}")


def expect_row_count_between(lesson, rows, lo, hi):
    ok = lo <= len(rows) <= hi
    return ExpectationResult(
        lesson, "expect_table_row_count_to_be_between", WARNING,
        f"{lo} <= row count <= {hi}", len(rows), [] if ok else [0],
        f"actual row count: {len(rows)}")


def expect_max_daily_volume(lesson, rows, column, max_per_day):
    counts = {}
    for r in rows:
        d = parse_date(r.get(column))
        if d is not None:
            counts[d] = counts.get(d, 0) + 1
    peak_day, peak = (max(counts.items(), key=lambda kv: kv[1])
                      if counts else (None, 0))
    ok = peak <= max_per_day
    return ExpectationResult(
        lesson, f"expect_daily_volume_to_not_exceed_{max_per_day}", WARNING,
        f"at most {max_per_day} rows per {column}", len(rows),
        [] if ok else [0], f"peak {peak} rows on {peak_day}")


# --- Lesson 8: cross-column business rules -----------------------------
def expect_total_matches_formula(lesson, rows):
    """total_pkr == quantity * unit_price_pkr * (1 - discount_pct/100)."""
    failing = []
    for r in rows:
        qty, price = parse_int(r.get("quantity")), parse_number(r.get("unit_price_pkr"))
        disc, total = parse_number(r.get("discount_pct")), parse_number(r.get("total_pkr"))
        if None in (qty, price, disc, total):
            continue  # owned by type / not-null lessons
        expected_total = qty * price * (100 - disc) / 100
        if abs(total - expected_total) > 0.01:
            failing.append(r["_row"])
    return _result(lesson, "expect_total_pkr_to_equal_qty_x_price_x_discount",
                   CRITICAL,
                   "total_pkr = quantity * unit_price_pkr * "
                   "(1 - discount_pct/100)", rows, failing)


def expect_delivery_not_before_order(lesson, rows):
    failing = []
    for r in rows:
        ordered, delivered = parse_date(r.get("order_date")), parse_date(r.get("delivery_date"))
        if ordered and delivered and delivered < ordered:
            failing.append(r["_row"])
    return _result(lesson, "expect_delivery_date_on_or_after_order_date",
                   CRITICAL, "delivery_date >= order_date when present",
                   rows, failing)


def expect_delivered_has_delivery_date(lesson, rows):
    failing = [r["_row"] for r in rows
               if r.get("status") == "delivered"
               and is_null(r.get("delivery_date"))]
    return _result(lesson, "expect_delivered_orders_to_have_delivery_date",
                   CRITICAL, "status=delivered implies delivery_date present",
                   rows, failing)
