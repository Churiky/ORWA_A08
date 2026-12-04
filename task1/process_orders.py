"""Task 1: Clean orders.csv and generate clean.csv, excluded.csv, and summary.json."""

import csv
import json
from pathlib import Path

USD_TO_VND_RATE = 24_800
SUPPORTED_CURRENCIES = {"VND", "USD"}
VALID_STATUS = "COMPLETED"


class UnexpectedDataError(ValueError):
    """Raised when a row has an anomaly not covered by the 5 specified exclusion reasons."""


def parse_int_strict(raw: str) -> int:
    """Parse a base-10 integer string without accepting floats or whitespace-only values."""
    stripped = raw.strip()
    if not stripped:
        raise ValueError("empty")
    if stripped[0] in ("+", "-"):
        digits = stripped[1:]
        if not digits.isdigit():
            raise ValueError(f"not an integer: {raw!r}")
    elif not stripped.isdigit():
        raise ValueError(f"not an integer: {raw!r}")
    return int(stripped)


def classify_row(row: dict[str, str], row_num: int, seen_order_ids: set[str]) -> tuple[str, dict | str]:
    """
    Classify a single CSV row according to the strict priority order:
    1. DUPLICATE
    2. STATUS
    3. MISSING_AMOUNT
    4. NEGATIVE_AMOUNT
    5. CURRENCY

    Returns ("valid", clean_record) or ("excluded", reason_code).
    """
    order_id = (row.get("order_id") or "").strip()
    customer_id = (row.get("customer_id") or "").strip()
    status = (row.get("status") or "").strip()
    raw_amount = row.get("amount")
    currency = (row.get("currency") or "").strip()

    if not order_id:
        raise UnexpectedDataError(f"Row {row_num}: missing order_id")

    # Mark order_id as seen on first encounter, even if this first row is later excluded
    is_duplicate = order_id in seen_order_ids
    seen_order_ids.add(order_id)

    if is_duplicate:
        return "excluded", "DUPLICATE"

    if status != VALID_STATUS:
        return "excluded", "STATUS"

    if raw_amount is None or raw_amount.strip() == "":
        return "excluded", "MISSING_AMOUNT"

    try:
        amount = parse_int_strict(raw_amount)
    except ValueError as exc:
        raise UnexpectedDataError(
            f"Row {row_num} (order_id={order_id}): invalid non-integer amount {raw_amount!r}"
        ) from exc

    if amount < 0:
        return "excluded", "NEGATIVE_AMOUNT"

    if currency not in SUPPORTED_CURRENCIES:
        return "excluded", "CURRENCY"

    if not customer_id:
        raise UnexpectedDataError(f"Row {row_num} (order_id={order_id}): missing customer_id")

    revenue_vnd = amount * USD_TO_VND_RATE if currency == "USD" else amount
    return "valid", {
        "order_id": order_id,
        "customer_id": customer_id,
        "revenue_vnd": revenue_vnd,
    }


def process_orders(input_csv: Path, output_dir: Path) -> dict:
    """Read input_csv, apply cleaning rules, and write clean.csv, excluded.csv, summary.json."""
    output_dir.mkdir(parents=True, exist_ok=True)
    clean_rows: list[dict] = []
    excluded_rows: list[dict] = []
    seen_order_ids: set[str] = set()
    revenue_by_customer: dict[str, int] = {}

    with input_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        expected_cols = ["order_id", "customer_id", "status", "amount", "currency"]
        if reader.fieldnames != expected_cols:
            raise UnexpectedDataError(
                f"Unexpected CSV header: {reader.fieldnames!r}, expected {expected_cols!r}"
            )

        for row_num, row in enumerate(reader, start=2):
            kind, payload = classify_row(row, row_num, seen_order_ids)
            if kind == "valid":
                assert isinstance(payload, dict)
                clean_rows.append(payload)
                cid = payload["customer_id"]
                revenue_by_customer[cid] = revenue_by_customer.get(cid, 0) + payload["revenue_vnd"]
            else:
                assert isinstance(payload, str)
                excluded_rows.append(
                    {
                        "row": row_num,
                        "order_id": (row.get("order_id") or "").strip(),
                        "reason": payload,
                    }
                )

    clean_path = output_dir / "clean.csv"
    with clean_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["order_id", "customer_id", "revenue_vnd"])
        writer.writeheader()
        writer.writerows(clean_rows)

    excluded_path = output_dir / "excluded.csv"
    with excluded_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["row", "order_id", "reason"])
        writer.writeheader()
        writer.writerows(excluded_rows)

    total_revenue = sum(r["revenue_vnd"] for r in clean_rows)
    sorted_customers = dict(sorted(revenue_by_customer.items()))
    summary = {
        "valid_orders": len(clean_rows),
        "revenue_vnd": total_revenue,
        "revenue_by_customer": sorted_customers,
    }

    summary_path = output_dir / "summary.json"
    with summary_path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        f.write("\n")

    return summary


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    result = process_orders(repo_root / "orders.csv", Path(__file__).resolve().parent)
    print(json.dumps(result, indent=2, ensure_ascii=False))
