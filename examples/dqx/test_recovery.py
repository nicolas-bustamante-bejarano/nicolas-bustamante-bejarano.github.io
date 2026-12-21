"""Run with python3 -B -m unittest -v test_recovery."""
import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from quality import BASE, CASES
from recovery import PREVIOUS, drill, open_db, run


class RecoveryTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "report.db"
        self.db = open_db(self.path)
        self.addCleanup(self.db.close)

    def report(self):
        # Read independently of the writer to assert committed results.
        with closing(open_db(self.path)) as reader:
            return [tuple(r) for r in reader.execute(
                "SELECT version, policy_id, cents FROM current_report ORDER BY policy_id")]

    def test_history_survives_reconnects(self):
        history = drill(self.path)
        self.assertEqual([r["attempt"] for r in history], [1, 2, 3, 4, 5])
        self.assertEqual([r["status"] for r in history],
                         ["published", "held", "failed", "published", "skipped"])
        self.assertEqual([r["version"] for r in history], [1, 1, 1, 2, 2])
        self.assertEqual([r["alert"] for r in history],
                         [None, "segment_mismatch", "write_interrupted", None, None])
        self.assertEqual([r["mismatches"] for r in history], [0, 2, 0, 0, 0])
        for r in history:
            self.assertEqual((r["published_rows"], r["published_cents"]), (4, 250_000))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0], 8)

    def test_interrupt_preserves_exact_previous_rows(self):
        run(self.db, 1, PREVIOUS)
        previous = self.report()
        self.assertEqual(previous[0], (1, "A1", 65_000))
        run(self.db, 2, CASES["offset"])
        self.assertEqual(self.report(), previous)
        run(self.db, 2, BASE, interrupt=True)
        self.assertEqual(self.report(), previous)
        run(self.db, 2, BASE)
        self.assertEqual(self.report(), [(2, row.policy_id, row.cents) for row in BASE])

    def test_audit_failure_aborts_publication(self):
        run(self.db, 1, PREVIOUS)
        self.db.execute("""
            CREATE TRIGGER audit_failure BEFORE INSERT ON attempts
            BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END
        """)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "audit unavailable"):
            run(self.db, 2, BASE)
        self.assertEqual(self.report()[0], (1, "A1", 65_000))

    def test_idempotent_replay_protects_immutable_versions(self):
        run(self.db, 1, PREVIOUS)
        run(self.db, 3, BASE)
        self.assertEqual(run(self.db, 3, reversed(BASE))["status"], "skipped")
        self.assertEqual(run(self.db, 1, PREVIOUS)["status"], "skipped")
        self.assertEqual(run(self.db, 2, BASE)["alert"], "stale_batch")
        self.assertEqual(run(self.db, 3, PREVIOUS)["alert"], "batch_conflict")
        self.assertEqual(self.report()[0], (3, "A1", 70_000))

    def test_duplicate_key_rolls_back_even_if_totals_match(self):
        duplicate = (BASE[0], replace(BASE[1], policy_id="A1"), *BASE[2:])
        result = run(self.db, 1, duplicate)
        self.assertEqual(result["alert"], "snapshot_constraint")
        self.assertEqual(self.report(), [])

    def test_row_errors_hold_while_warnings_publish(self):
        result = run(self.db, 1, CASES["missing"])
        self.assertEqual((result["errors"], result["alert"], result["version"]),
                         (1, "row_error", None))
        result = run(self.db, 1, CASES["warn"])
        self.assertEqual((result["warnings"], result["status"]), (1, "published"))


if __name__ == "__main__":
    unittest.main()
