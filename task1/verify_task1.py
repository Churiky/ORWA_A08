"""Independent verification tests for Task 1."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

TASK1_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK1_DIR.parent
if str(TASK1_DIR) not in sys.path:
    sys.path.insert(0, str(TASK1_DIR))

from process_orders import USD_TO_VND_RATE, process_orders  # noqa: E402


class TestTask1Orders(unittest.TestCase):
    def setUp(self) -> None:
        self.orders_csv = REPO_ROOT / "orders.csv"
        self.clean_csv = TASK1_DIR / "clean.csv"
        self.excluded_csv = TASK1_DIR / "excluded.csv"
        self.summary_json = TASK1_DIR / "summary.json"

    def test_outputs_exist_and_reconcile(self) -> None:
        with self.orders_csv.open("r", encoding="utf-8", newline="") as f:
            source_rows = list(csv.DictReader(f))

        with self.clean_csv.open("r", encoding="utf-8", newline="") as f:
            clean_reader = csv.DictReader(f)
            self.assertEqual(clean_reader.fieldnames, ["order_id", "customer_id", "revenue_vnd"])
            clean_rows = list(clean_reader)

        with self.excluded_csv.open("r", encoding="utf-8", newline="") as f:
            excluded_reader = csv.DictReader(f)
            self.assertEqual(excluded_reader.fieldnames, ["row", "order_id", "reason"])
            excluded_rows = list(excluded_reader)

        with self.summary_json.open("r", encoding="utf-8") as f:
            summary = json.load(f)

        # Total row conservation
        self.assertEqual(len(source_rows), len(clean_rows) + len(excluded_rows))
        self.assertEqual(summary["valid_orders"], len(clean_rows))

        # No duplicate order_id in clean.csv
        clean_ids = [r["order_id"] for r in clean_rows]
        self.assertEqual(len(clean_ids), len(set(clean_ids)))

        # Every excluded reason is in allowed set and row numbers are >= 2
        allowed_reasons = {"DUPLICATE", "STATUS", "MISSING_AMOUNT", "NEGATIVE_AMOUNT", "CURRENCY"}
        for r in excluded_rows:
            self.assertIn(r["reason"], allowed_reasons)
            row_num = int(r["row"])
            self.assertGreaterEqual(row_num, 2)
            self.assertLessEqual(row_num, len(source_rows) + 1)
            self.assertEqual(source_rows[row_num - 2]["order_id"], r["order_id"])

        # Revenue reconciliation
        recomputed_total = 0
        recomputed_by_customer: dict[str, int] = {}
        source_by_first_id: dict[str, tuple[int, dict]] = {}
        for idx, row in enumerate(source_rows, start=2):
            if row["order_id"] not in source_by_first_id:
                source_by_first_id[row["order_id"]] = (idx, row)

        for r in clean_rows:
            rev = int(r["revenue_vnd"])
            self.assertGreaterEqual(rev, 0)
            recomputed_total += rev
            cid = r["customer_id"]
            recomputed_by_customer[cid] = recomputed_by_customer.get(cid, 0) + rev

            # Verify first occurrence & exact conversion
            _, src = source_by_first_id[r["order_id"]]
            self.assertEqual(src["status"], "COMPLETED")
            expected_rev = int(src["amount"]) * USD_TO_VND_RATE if src["currency"] == "USD" else int(src["amount"])
            self.assertEqual(rev, expected_rev)

        self.assertEqual(summary["revenue_vnd"], recomputed_total)
        self.assertEqual(sum(summary["revenue_by_customer"].values()), recomputed_total)
        self.assertEqual(summary["revenue_by_customer"], dict(sorted(recomputed_by_customer.items())))

    def test_specific_edge_cases_in_source(self) -> None:
        with self.excluded_csv.open("r", encoding="utf-8", newline="") as f:
            excluded_by_row = {int(r["row"]): r for r in csv.DictReader(f)}

        with self.clean_csv.open("r", encoding="utf-8", newline="") as f:
            clean_by_id = {r["order_id"]: r for r in csv.DictReader(f)}

        # Row 3 O012 is MISSING_AMOUNT; Row 8 O012 is DUPLICATE (priority check)
        self.assertEqual(excluded_by_row[3]["order_id"], "O012")
        self.assertEqual(excluded_by_row[3]["reason"], "MISSING_AMOUNT")
        self.assertEqual(excluded_by_row[8]["order_id"], "O012")
        self.assertEqual(excluded_by_row[8]["reason"], "DUPLICATE")

        # Row 16 O024 EUR -> CURRENCY
        self.assertEqual(excluded_by_row[16]["reason"], "CURRENCY")

        # Row 20 O018 -100 -> NEGATIVE_AMOUNT
        self.assertEqual(excluded_by_row[20]["reason"], "NEGATIVE_AMOUNT")

        # Row 36 O030 amount 0 -> valid, Row 48 O030 -> DUPLICATE
        self.assertIn("O030", clean_by_id)
        self.assertEqual(int(clean_by_id["O030"]["revenue_vnd"]), 0)
        self.assertEqual(excluded_by_row[48]["reason"], "DUPLICATE")

        # Row 46 O006 28 USD -> 694400 VND, Row 50 O006 -> DUPLICATE
        self.assertIn("O006", clean_by_id)
        self.assertEqual(int(clean_by_id["O006"]["revenue_vnd"]), 28 * 24_800)
        self.assertEqual(excluded_by_row[50]["reason"], "DUPLICATE")

    def test_priority_order_on_synthetic_fixture(self) -> None:
        """Verify DUPLICATE > STATUS > MISSING_AMOUNT > NEGATIVE_AMOUNT > CURRENCY."""
        csv_content = (
            "order_id,customer_id,status,amount,currency\n"
            "A1,C1,PENDING,-5,EUR\n"      # STATUS (first occurrence, not duplicate)
            "A1,C1,PENDING,-5,EUR\n"      # DUPLICATE (beats STATUS/NEGATIVE/CURRENCY)
            "A2,C1,COMPLETED,,EUR\n"      # MISSING_AMOUNT (beats CURRENCY)
            "A3,C1,COMPLETED,-10,EUR\n"   # NEGATIVE_AMOUNT (beats CURRENCY)
            "A4,C1,COMPLETED,100,EUR\n"   # CURRENCY
            "A5,C2,COMPLETED,0,VND\n"     # Valid with 0 revenue
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            in_csv = tmp_path / "orders.csv"
            in_csv.write_text(csv_content, encoding="utf-8")
            out_dir = tmp_path / "out"
            summary = process_orders(in_csv, out_dir)

            self.assertEqual(summary["valid_orders"], 1)
            self.assertEqual(summary["revenue_vnd"], 0)
            self.assertEqual(summary["revenue_by_customer"], {"C2": 0})

            with (out_dir / "excluded.csv").open("r", encoding="utf-8", newline="") as f:
                reasons = [(int(r["row"]), r["reason"]) for r in csv.DictReader(f)]
            self.assertEqual(
                reasons,
                [
                    (2, "STATUS"),
                    (3, "DUPLICATE"),
                    (4, "MISSING_AMOUNT"),
                    (5, "NEGATIVE_AMOUNT"),
                    (6, "CURRENCY"),
                ],
            )


if __name__ == "__main__":
    unittest.main()
