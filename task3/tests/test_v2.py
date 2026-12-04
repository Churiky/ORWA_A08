"""Automated tests for Task 3 (Payment calculator v2 and v1 backward compatibility)."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

TASK3_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = TASK3_DIR.parent
TASK2_DIR = REPO_ROOT / "task2"

for p in (str(TASK3_DIR), str(TASK2_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from v1 import calculate_order_v1  # noqa: E402
from v2 import calculate_order_v2, process_batch_v2  # noqa: E402


class TestPaymentV2(unittest.TestCase):
    def test_eligible_zero_and_large_subtotal(self) -> None:
        # eligible = 0 -> no discount, free shipping from subtotal >= 1,140,000, total from full subtotal
        res = calculate_order_v2(
            {"id": "E0", "subtotal": 1_200_000, "shipping": 30_000, "eligible": 0}
        )
        self.assertEqual(
            res,
            {
                "id": "E0",
                "automatic_discount": 0,
                "voucher_discount": 0,
                "shipping": 0,
                "total": 1_200_000,
            },
        )

    def test_eligible_threshold_560000_vs_560001(self) -> None:
        # eligible = 560,000 -> no discount even though subtotal > 560,000
        res_eq = calculate_order_v2(
            {"id": "EQ", "subtotal": 800_000, "shipping": 30_000, "eligible": 560_000}
        )
        self.assertEqual(res_eq["automatic_discount"], 0)
        self.assertEqual(res_eq["shipping"], 30_000)
        self.assertEqual(res_eq["total"], 830_000)

        # eligible = 560,001 -> discount 61,600
        res_ab = calculate_order_v2(
            {"id": "AB", "subtotal": 800_000, "shipping": 30_000, "eligible": 560_001}
        )
        self.assertEqual(res_ab["automatic_discount"], 61_600)
        self.assertEqual(res_ab["shipping"], 30_000)
        self.assertEqual(res_ab["total"], 800_000 - 61_600 + 30_000)

    def test_cross_threshold_scenarios(self) -> None:
        # Low eligible (no discount), high subtotal (>= 1,140,000 -> free shipping)
        res_free_ship_no_disc = calculate_order_v2(
            {"id": "C1", "subtotal": 1_140_000, "shipping": 45_000, "eligible": 500_000}
        )
        self.assertEqual(res_free_ship_no_disc["automatic_discount"], 0)
        self.assertEqual(res_free_ship_no_disc["shipping"], 0)
        self.assertEqual(res_free_ship_no_disc["total"], 1_140_000)

        # High eligible (discount), low subtotal (< 1,140,000 -> shipping charged)
        res_disc_with_ship = calculate_order_v2(
            {"id": "C2", "subtotal": 1_139_999, "shipping": 45_000, "eligible": 1_000_000}
        )
        self.assertEqual(res_disc_with_ship["automatic_discount"], 105_000)
        self.assertEqual(res_disc_with_ship["shipping"], 45_000)
        self.assertEqual(res_disc_with_ship["total"], 1_139_999 - 105_000 + 45_000)

        # eligible = subtotal - 1
        res_sub_minus_1 = calculate_order_v2(
            {"id": "C3", "subtotal": 600_000, "shipping": 20_000, "eligible": 599_999}
        )
        self.assertEqual(res_sub_minus_1["automatic_discount"], 599_999 * 11 // 100)
        self.assertEqual(res_sub_minus_1["total"], 600_000 - (599_999 * 11 // 100) + 20_000)

    def test_eligible_invalid_inputs(self) -> None:
        invalid_cases = [
            {"id": "NEG", "subtotal": 100_000, "shipping": 0, "eligible": -1},
            {"id": "GT", "subtotal": 100_000, "shipping": 0, "eligible": 100_001},
            {"id": "BOOL_T", "subtotal": 100_000, "shipping": 0, "eligible": True},
            {"id": "BOOL_F", "subtotal": 100_000, "shipping": 0, "eligible": False},
            {"id": "STR", "subtotal": 100_000, "shipping": 0, "eligible": "50000"},
            {"id": "NULL", "subtotal": 100_000, "shipping": 0, "eligible": None},
            {"id": "FLT", "subtotal": 100_000, "shipping": 0, "eligible": 50000.5},
            {"id": "MISS", "subtotal": 100_000, "shipping": 0},
        ]
        for case in invalid_cases:
            with self.subTest(case=case["id"]):
                res = calculate_order_v2(case)
                self.assertEqual(res, {"id": case["id"], "error": "INVALID_INPUT"})
                self.assertEqual(set(res.keys()), {"id", "error"})

    def test_batch_isolation_and_output_schema(self) -> None:
        batch = [
            {"id": "V1", "subtotal": 700_000, "shipping": 25_000, "eligible": 600_000, "extra": 123},
            {"id": "V2", "subtotal": 700_000, "shipping": 25_000, "eligible": 700_001},
            {"id": "V3", "subtotal": 1_200_000, "shipping": 25_000, "eligible": 1_200_000},
        ]
        results = process_batch_v2(batch)
        self.assertEqual([r["id"] for r in results], ["V1", "V2", "V3"])
        self.assertEqual(
            set(results[0].keys()),
            {"id", "automatic_discount", "voucher_discount", "shipping", "total"},
        )
        self.assertNotIn("eligible", results[0])
        self.assertEqual(results[0]["voucher_discount"], 0)
        self.assertEqual(results[1], {"id": "V2", "error": "INVALID_INPUT"})
        self.assertEqual(results[2]["shipping"], 0)
        self.assertEqual(results[2]["automatic_discount"], 105_000)

    def test_backward_compatibility_with_v1_when_eligible_equals_subtotal(self) -> None:
        regression_cases = [
            ("R0", 0, 0),
            ("R1", 0, 30_000),
            ("R2", 560_000, 30_000),
            ("R3", 560_001, 30_000),
            ("R4", 600_005, 15_000),
            ("R5", 1_000_000, 40_000),
            ("R6", 1_139_999, 50_000),
            ("R7", 1_140_000, 50_000),
            ("R8", 1_000_000_000, 1_000_000_000),
            ("R_INV_NEG", -1, 0),
            ("R_INV_BOOL", True, 0),
            ("R_INV_OVER", 1_000_000_001, 10_000),
            ("R_INV_STR", "100", 0),
        ]
        for oid, subtotal, shipping in regression_cases:
            with self.subTest(oid=oid):
                out_v1 = calculate_order_v1({"id": oid, "subtotal": subtotal, "shipping": shipping})
                out_v2 = calculate_order_v2(
                    {"id": oid, "subtotal": subtotal, "shipping": shipping, "eligible": subtotal}
                )
                self.assertEqual(out_v2, out_v1)

    def test_cli_file_and_stdin_with_sample_v2(self) -> None:
        sample_path = REPO_ROOT / "sample_v2.json"
        v2_script = TASK3_DIR / "v2.py"

        proc_file = subprocess.run(
            [sys.executable, str(v2_script), str(sample_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        proc_stdin = subprocess.run(
            [sys.executable, str(v2_script)],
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
