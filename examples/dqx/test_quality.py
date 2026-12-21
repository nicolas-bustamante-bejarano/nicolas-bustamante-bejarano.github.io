"""Run from the same directory with python3 -m unittest -v."""
import unittest
from dataclasses import replace
from quality import BALANCES, BASE, CASES, Booking, reference


class GateTest(unittest.TestCase):
    def test_clean(self):
        result = reference(BASE)
        self.assertTrue(result["release"])
        self.assertEqual(result["errors"] + result["warnings"], 0)

    def test_equal_totals_hide_offsetting_differences(self):
        rows = CASES["offset"]
        self.assertEqual(sum(x.cents for x in rows), sum(BALANCES.values()))
        result = reference(rows)
        self.assertEqual(result["errors"], 0)
        self.assertEqual([g["actual"] - g["expected"] for g in result["groups"]],
                         [25_000, -25_000, 0])
        self.assertFalse(result["release"])

    def test_reject_blank_and_null_ids(self):
        for value in ("", "  ", None):
            with self.subTest(value=value):
                r = reference([replace(BASE[0], policy_id=value), *BASE[1:]])
                self.assertEqual(r["errors"], 1)
                self.assertEqual(r["groups"][0]["actual"], 50_000)
                self.assertFalse(r["release"])

    def test_warning_alone_flows_through_once(self):
        r = reference(CASES["warn"])
        self.assertTrue(r["release"])
        self.assertEqual(r["warnings"], 1)
        self.assertEqual(sum(g["actual"] for g in r["groups"]), 250_000)

    def test_reference_only_group(self):
        r = reference(BASE, {**BALANCES, "Property": 0})
        self.assertFalse(r["release"])

    def test_unexpected_zero_group(self):
        self.assertFalse(reference([*BASE, Booking("U1", "Other", 0, "East")])["release"])

    def test_empty_input_fails_closed(self):
        self.assertFalse(reference([], {})["release"])
        self.assertFalse(reference([])["release"])

    def test_warning_and_error_same_row(self):
        r = reference([replace(BASE[0], territory=None, policy_id=None), *BASE[1:]])
        self.assertEqual((r["warnings"], r["errors"]), (1, 1))
        self.assertFalse(r["release"])

    def test_errors_cannot_be_hidden_by_totals(self):
        rows = [*BASE, Booking(None, "Auto", 0, "West")]
        self.assertFalse(reference(rows)["release"])


if __name__ == "__main__":
    unittest.main()
