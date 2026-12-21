"""Run python3 -B -m unittest discover -s examples/sql -v from the project root."""
import sqlite3
import unittest
from pathlib import Path


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(Path(__file__).with_name("history.sql").read_text(encoding="utf-8"))

    def test_latest_only_loses_two_years(self):
        self.assertEqual(self.db.execute("SELECT * FROM latest_only").fetchall(),
                         [("A", 101, 2025, 1, 30)])
        years = self.db.execute("SELECT DISTINCT policy_year FROM location_history ORDER BY 1")
        self.assertEqual(years.fetchall(), [(2023,), (2024,), (2025,)])

    def test_keeps_all_locations_on_latest_revision_per_year(self):
        rows = self.db.execute("""
            SELECT policy_year, revision, location_id FROM location_history
            ORDER BY policy_year, location_id
        """)
        self.assertEqual(rows.fetchall(), [(2023, 1, 10), (2024, 2, 20),
                                           (2024, 2, 30), (2025, 1, 30)])

    def test_same_number_in_another_source_remains_separate(self):
        self.db.execute("INSERT INTO policy_version VALUES ('B', 101, 2024, 2)")
        self.db.execute("INSERT INTO location VALUES ('B', 101, 2024, 2, 90)")
        rows = self.db.execute("""
            SELECT source, location_id FROM location_history
            WHERE policy_year = 2024 ORDER BY source, location_id
        """)
        self.assertEqual(rows.fetchall(), [("A", 20), ("A", 30), ("B", 90)])

    def test_late_correction_changes_only_its_own_year(self):
        self.db.execute("INSERT INTO policy_version VALUES ('A', 101, 2023, 2)")
        self.db.execute("INSERT INTO location VALUES ('A', 101, 2023, 2, 40)")
        rows = self.db.execute("""
            SELECT policy_year, location_id FROM location_history ORDER BY policy_year, location_id
        """)
        self.assertEqual(rows.fetchall(), [(2023, 40), (2024, 20), (2024, 30), (2025, 30)])


if __name__ == "__main__":
    unittest.main()
