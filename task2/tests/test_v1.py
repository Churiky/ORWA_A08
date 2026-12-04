"""Automated tests for Task 2 (Payment calculator v1)."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

TASK2_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = TASK2_DIR.parent
if str(TASK2_DIR) not in sys.path:
    sys.path.insert(0, str(TASK2_DIR))

from v1 import calculate_order_v1, process_batch_v1  # noqa: E402


class TestPaymentV1(unittest.TestCase):
    def test_zero_subtotal_and_shipping(self) -> None:
        res = calculate_order_v1({"id": "O1", "subtotal": 0, "shipping": 0})
        self.assertEqual(
            res,
            {
                "id": "O1",
                "automatic_discount": 0,
                "voucher_discount": 0,
                "shipping": 0,
                "total": 0,
            },
        )

    def test_discount_threshold_560000_vs_560001(self) -> None:
        # Exactly 560,000 -> no discount
        res_eq = calculate_order_v1({"id": "EQ", "subtotal": 560_000, "shipping": 30_000})
        self.assertEqual(res_eq["automatic_discount"], 0)
        self.assertEqual(res_eq["shipping"], 30_000)
        self.assertEqual(res_eq["total"], 590_000)

        # 560,001 -> 560001 * 11 // 100 = 61600.11 -> floor 61,600
        res_above = calculate_order_v1({"id": "AB", "subtotal": 560_001, "shipping": 30_000})
        self.assertEqual(res_above["automatic_discount"], 61_600)
        self.assertEqual(res_above["shipping"], 30_000)
        self.assertEqual(res_above["total"], 560_001 - 61_600 + 30_000)

    def test_floor_rounding_and_discount_cap(self) -> None:
        # 600,005 * 11 / 100 = 66000.55 -> floor 66,000
        res_floor = calculate_order_v1({"id": "FL", "subtotal": 600_005, "shipping": 25_000})
        self.assertEqual(res_floor["automatic_discount"], 66_000)
        self.assertEqual(res_floor["total"], 600_005 - 66_000 + 25_000)

        # 1,000,000 * 11% = 110,000 -> capped at 105,000
        res_cap = calculate_order_v1({"id": "CAP", "subtotal": 1_000_000, "shipping": 40_000})
        self.assertEqual(res_cap["automatic_discount"], 105_000)
        self.assertEqual(res_cap["shipping"], 40_000)
        self.assertEqual(res_cap["total"], 1_000_000 - 105_000 + 40_000)

    def test_free_shipping_threshold_and_no_discount_on_shipping(self) -> None:
        # 1,139,999 -> shipping still charged; discount capped at 105,000
        res_below = calculate_order_v1({"id": "FS1", "subtotal": 1_139_999, "shipping": 50_000})
        self.assertEqual(res_below["automatic_discount"], 105_000)
        self.assertEqual(res_below["shipping"], 50_000)
        self.assertEqual(res_below["total"], 1_139_999 - 105_000 + 50_000)

        # 1,140,000 -> free shipping (0)
        res_free = calculate_order_v1({"id": "FS2", "subtotal": 1_140_000, "shipping": 50_000})
        self.assertEqual(res_free["automatic_discount"], 105_000)
        self.assertEqual(res_free["shipping"], 0)
        self.assertEqual(res_free["total"], 1_140_000 - 105_000)

        # High subtotal with large shipping: discount does not apply to shipping
        res_big_ship = calculate_order_v1({"id": "FS3", "subtotal": 600_000, "shipping": 500_000})
        self.assertEqual(res_big_ship["automatic_discount"], 66_000)
        self.assertEqual(res_big_ship["shipping"], 500_000)
        self.assertEqual(res_big_ship["total"], 600_000 - 66_000 + 500_000)

    def test_max_boundary_1_billion(self) -> None:
        res = calculate_order_v1({"id": "MAX", "subtotal": 1_000_000_000, "shipping": 1_000_000_000})
        self.assertEqual(res["automatic_discount"], 105_000)
        self.assertEqual(res["shipping"], 0)
        self.assertEqual(res["voucher_discount"], 0)
        self.assertEqual(res["total"], 1_000_000_000 - 105_000)

    def test_invalid_inputs_rejected(self) -> None:
        invalid_cases = [
            {"id": "NEG1", "subtotal": -1, "shipping": 0},
            {"id": "NEG2", "subtotal": 0, "shipping": -100},
            {"id": "OVER1", "subtotal": 1_000_000_001, "shipping": 0},
            {"id": "OVER2", "subtotal": 0, "shipping": 1_000_000_001},
            {"id": "BOOL1", "subtotal": True, "shipping": 0},
            {"id": "BOOL2", "subtotal": 0, "shipping": False},
            {"id": "STR1", "subtotal": "100000", "shipping": 0},
            {"id": "STR2", "subtotal": 0, "shipping": "30000"},
            {"id": "NULL1", "subtotal": None, "shipping": 0},
            {"id": "NULL2", "subtotal": 0, "shipping": None},
            {"id": "FLT1", "subtotal": 100.5, "shipping": 0},
            {"id": "FLT2", "subtotal": 0, "shipping": 10.0},
            {"id": "MISS1", "subtotal": 1000},
            {"id": "MISS2", "shipping": 1000},
        ]
        for case in invalid_cases:
            with self.subTest(case=case["id"]):
                res = calculate_order_v1(case)
                self.assertEqual(res, {"id": case["id"], "error": "INVALID_INPUT"})
                self.assertEqual(set(res.keys()), {"id", "error"})

    def test_batch_isolation_extra_fields_order_and_voucher(self) -> None:
        batch = [
            {"id": "B1", "subtotal": 600_000, "shipping": 30_000, "extra": "ignored"},
            {"id": "B2", "subtotal": True, "shipping": 30_000},
            {"id": "B3", "subtotal": 1_200_000, "shipping": 25_000, "voucher": "SAVE50"},
        ]
        results = process_batch_v1(batch)
        self.assertEqual([r["id"] for r in results], ["B1", "B2", "B3"])
        self.assertEqual(
            set(results[0].keys()),
            {"id", "automatic_discount", "voucher_discount", "shipping", "total"},
        )
        self.assertEqual(results[0]["voucher_discount"], 0)
        self.assertEqual(results[1], {"id": "B2", "error": "INVALID_INPUT"})
        self.assertEqual(results[2]["voucher_discount"], 0)
        self.assertEqual(results[2]["shipping"], 0)
        self.assertEqual(results[2]["total"], 1_200_000 - 105_000)

    def test_cli_file_and_stdin_with_sample_v1(self) -> None:
        sample_path = REPO_ROOT / "sample_v1.json"
        v1_script = TASK2_DIR / "v1.py"

        proc_file = subprocess.run(
            [sys.executable, str(v1_script), str(sample_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        proc_stdin = subprocess.run(
            [sys.executable, str(v1_script)],
            input=sample_path.read_text(encoding="utf-8"),
            capture_output=True,
            text=True,
            check=True,
        )
        out_file = json.loads(proc_file.stdout)
        out_stdin = json.loads(proc_stdin.stdout)
        self.assertEqual(out_file, out_stdin)
        self.assertEqual([r["id"] for r in out_file], ["S1", "S2", "S3"])


if __name__ == "__main__":
    unittest.main()
