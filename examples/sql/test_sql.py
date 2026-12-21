"""From the repository root, run python3 -B -m unittest discover -s examples/sql -v."""
import sqlite3
import unittest
from pathlib import Path


class SQLExample(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(Path(__file__).with_name(self.script).read_text(encoding="utf-8"))
        # Each script also contains six assertions enforced with CHECK constraints.
        count, passed = self.db.execute("SELECT COUNT(*), SUM(passed) FROM checks").fetchone()
        self.assertGreaterEqual(count, 6)
        self.assertEqual(passed, count)


class PolicyTests(SQLExample):
    script = "policy.sql"

    def policies(self):
        return self.db.execute(
            "SELECT source, policy_id, premium, paid FROM policy_totals ORDER BY source, policy_id"
        ).fetchall()

    def test_equal_premiums_and_reused_ids_survive_join(self):
        self.assertEqual(self.policies(), [
            ("A", 101, 800, 375), ("A", 102, 500, 0), ("B", 101, 500, 125)
        ])

    def test_more_claims_change_only_the_correct_payout(self):
        self.db.executemany("INSERT INTO claim VALUES (?, 'B', 101, ?)", [(4, 50), (5, 50)])
        self.assertEqual(self.policies(), [
            ("A", 101, 800, 375), ("A", 102, 500, 0), ("B", 101, 500, 225)
        ])

    def test_no_claims_retains_all_policies(self):
        self.db.execute("DELETE FROM claim")
        self.assertEqual(self.policies(), [
            ("A", 101, 800, 0), ("A", 102, 500, 0), ("B", 101, 500, 0)
        ])

    def test_claim_must_reference_the_correct_source(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO claim VALUES (4, 'B', 102, 50)")


class FleetTests(SQLExample):
    script = "fleetplan.sql"

    def setUp(self):
        super().setUp()
        # Replace the script's intentionally invalid final input with a correction.
        self.db.execute("DELETE FROM incoming_trip")
        self.db.executemany("INSERT INTO incoming_trip VALUES (?, ?)", [
            ("2026-01-31 23:59:59", 1700), ("2026-01-31 23:59:59", 1700)
        ])

    def publish(self, rows=2, release="2026-04-10", index=3194):
        self.db.execute("INSERT INTO load_batch VALUES ('2026-01', ?, ?, ?)", (rows, release, index))

    def snapshot(self):
        trips = self.db.execute("SELECT * FROM trip ORDER BY month, pickup_local, fare_cents").fetchall()
        prices = self.db.execute("SELECT * FROM cpi ORDER BY month, released").fetchall()
        return trips, prices

    def test_corrected_month_and_revision_are_idempotent(self):
        self.publish()
        first = self.snapshot()
        self.assertEqual(first, ([
            ("2025-12", "2025-12-30 21:00:00", 1100),
            ("2026-01", "2026-01-31 23:59:59", 1700),
            ("2026-01", "2026-01-31 23:59:59", 1700),
        ], [
            ("2026-01", "2026-02-12", 3191),
            ("2026-01", "2026-03-11", 3193),
            ("2026-01", "2026-04-10", 3194),
        ]))
        self.publish()
        self.assertEqual(self.snapshot(), first)

    def test_rejected_batches_do_not_write_either_table(self):
        before = self.snapshot()
        for invalid in ({"rows": 3}, {"release": "2026-03-11"}, {"index": 0}):
            with self.subTest(invalid=invalid):
                writes = self.db.total_changes
                self.publish(**invalid)
                self.assertEqual(self.db.total_changes, writes)
                self.assertEqual(self.snapshot(), before)

    def test_boundary_error_then_repair(self):
        before = self.snapshot()
        self.db.execute("INSERT INTO incoming_trip VALUES ('2026-02-01 00:00:00', 100)")
        self.publish(rows=3)
        self.assertEqual(self.snapshot(), before)
        self.db.execute("DELETE FROM incoming_trip WHERE fare_cents = 100")
        self.publish()
        trips, prices = self.snapshot()
        self.assertEqual(sum(fare for month, _, fare in trips if month == "2026-01"), 3400)
        self.assertEqual(prices[-1], ("2026-01", "2026-04-10", 3194))

    def test_failure_writing_cpi_rolls_back_trip_replacement(self):
        before = self.snapshot()
        self.db.execute("""
            CREATE TEMP TRIGGER simulate_failure BEFORE INSERT ON cpi
            BEGIN SELECT RAISE(ABORT, 'CPI write failed'); END
        """)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "CPI write failed"):
            self.publish()
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
