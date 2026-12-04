"""Task 3: Payment calculator v2 with eligible amount."""

import json
import sys
from pathlib import Path
from typing import Any

MAX_AMOUNT = 1_000_000_000
DISCOUNT_THRESHOLD = 560_000
DISCOUNT_RATE_NUM = 11
DISCOUNT_RATE_DEN = 100
DISCOUNT_CAP = 105_000
FREE_SHIPPING_THRESHOLD = 1_140_000


def is_valid_money(value: Any, min_val: int = 0, max_val: int = MAX_AMOUNT) -> bool:
    """Strictly validate integer money amount (rejects bool, float, str, None)."""
    return type(value) is int and min_val <= value <= max_val


def calculate_order_v2(item: Any) -> dict[str, Any]:
    """
    Validate and calculate payment fields for a single v2 order item.

    Discount eligibility and 11% calculation use `eligible`, while free shipping
    and `total` continue to use full `subtotal`.
    """
    if not isinstance(item, dict):
        return {"id": None, "error": "INVALID_INPUT"}

    order_id = item.get("id")
    if type(order_id) is not str or order_id == "":
        return {"id": order_id, "error": "INVALID_INPUT"}

    if "subtotal" not in item or "shipping" not in item or "eligible" not in item:
        return {"id": order_id, "error": "INVALID_INPUT"}

    subtotal = item["subtotal"]
    shipping = item["shipping"]
    eligible = item["eligible"]

    if not (
        is_valid_money(subtotal)
        and is_valid_money(shipping)
        and is_valid_money(eligible, min_val=0, max_val=subtotal)
    ):
        return {"id": order_id, "error": "INVALID_INPUT"}

    automatic_discount = (
        min(eligible * DISCOUNT_RATE_NUM // DISCOUNT_RATE_DEN, DISCOUNT_CAP)
        if eligible > DISCOUNT_THRESHOLD
        else 0
    )
    shipping_after_rule = 0 if subtotal >= FREE_SHIPPING_THRESHOLD else shipping
    voucher_discount = 0
    total = subtotal - automatic_discount - voucher_discount + shipping_after_rule

    return {
        "id": order_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": shipping_after_rule,
        "total": total,
    }


def process_batch_v2(items: list[Any]) -> list[dict[str, Any]]:
    """Process a JSON array of v2 orders without stopping on individual errors."""
    return [calculate_order_v2(item) for item in items]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        if args:
            raw_text = Path(args[0]).read_text(encoding="utf-8")
        else:
            raw_text = sys.stdin.read()
        data = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error reading JSON input: {exc}", file=sys.stderr)
        return 1

    if not isinstance(data, list):
        print("Error: top-level JSON input must be an array.", file=sys.stderr)
        return 1

    output = process_batch_v2(data)
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
