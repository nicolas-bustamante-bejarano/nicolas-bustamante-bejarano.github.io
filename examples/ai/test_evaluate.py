"""Run from the root with python3 -B -m unittest discover -s examples/ai -v."""
import json
import sqlite3
import unittest

from evaluate import BASE, FIXTURE, HERE, answers, evaluate, report


class AnswerChecks(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(FIXTURE)

    def test_passes_depend_on_the_fixture(self):
        passed = {
            case["id"]: [row["id"] for row in case["candidates"] if row["passed"]]
            for case in report()["cases"]
        }
        self.assertEqual(passed, {
            "baseline": ["grouped"],
            "one_claim": ["direct", "grouped"],
            "unique_prices": ["distinct", "grouped"],
        })

    def test_same_policy_number_in_two_sources(self):
        self.assertEqual(answers(self.db, "A", 101)["grouped"], (800, 375))
        self.assertEqual(answers(self.db, "B", 101)["grouped"], (500, 125))

    def test_total_can_match_while_policies_are_wrong(self):
        self.db.execute("UPDATE claim SET source = 'B' WHERE claim_id = 1")
        self.assertEqual(answers(self.db)["grouped"], (1800, 500))
        result = evaluate(self.db, BASE)
        self.assertFalse(any(row["passed"] for row in result["candidates"]))

    def test_no_claims_still_includes_every_premium(self):
        self.db.execute("DELETE FROM claim")
        self.assertEqual(answers(self.db)["grouped"], (1800, 0))

    def test_published_output_is_current(self):
        self.assertEqual(report(), json.loads((HERE / "results.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
