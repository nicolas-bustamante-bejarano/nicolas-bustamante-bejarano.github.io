"""Repeatable acceptance checks for three fixed answers to one policy question."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURE = (HERE.parent / "sql" / "policy.sql").read_text(encoding="utf-8")
SQL = (HERE / "candidates.sql").read_text(encoding="utf-8")
QUESTION = "What is the total premium for all policies, and how much did we pay in claims?"
LABELS = {"direct": "Direct join", "distinct": "SUM(DISTINCT)", "grouped": "Group claims first"}

# The agreed answers are independent of the queries, in whole dollars.
# Each tuple gives the premium and claims paid for one (source, policy_id).
BASE = {("A", 101): (800, 375), ("A", 102): (500, 0), ("B", 101): (500, 125)}
CASES = [
    ("baseline", "Original policies", "", BASE),
    ("one_claim", "At most one claim per policy",
     "DELETE FROM claim WHERE claim_id = 2",
     {**BASE, ("A", 101): (800, 200)}),
    ("unique_prices", "Different premiums for every policy",
     "UPDATE policy SET premium = 600 WHERE source = 'B' AND policy_id = 101",
     {**BASE, ("B", 101): (600, 125)}),
]


def answers(db, source=None, policy_id=None):
    rows = db.execute(SQL, {"source": source, "policy_id": policy_id}).fetchall()
    if len(rows) != len(LABELS) or {row[0] for row in rows} != set(LABELS):
        raise AssertionError("Expected exactly one result per candidate")
    return {name: (premium, paid) for name, premium, paid in rows}


def evaluate(db, expected):
    if set(db.execute("SELECT source, policy_id FROM policy")) != set(expected):
        raise AssertionError("Policy list differs from the agreed fixture")
    premium, paid = map(sum, zip(*expected.values()))
    totals = answers(db)
    individual = {key: answers(db, *key) for key in expected}
    candidates = []
    for name, label in LABELS.items():
        matches = all(individual[key][name] == amounts for key, amounts in expected.items())
        candidates.append({
            "id": name, "label": label,
            "premium": totals[name][0], "paid": totals[name][1],
            "passed": matches and totals[name] == (premium, paid),
        })
    return {"expected": {"premium": premium, "paid": paid}, "candidates": candidates}


def report():
    cases = []
    for key, label, change, expected in CASES:
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(FIXTURE)
            if change:
                db.execute(change)
            cases.append({"id": key, "label": label, **evaluate(db, expected)})
    return {"question": QUESTION, "cases": cases}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
