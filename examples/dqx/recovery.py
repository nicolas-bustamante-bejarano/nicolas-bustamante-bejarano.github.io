"""Publish synthetic snapshots in SQLite and report the results of each attempt."""
import json
import sqlite3
from contextlib import closing
from dataclasses import astuple, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from quality import BASE, CASES, reference


PREVIOUS = (replace(BASE[0], cents=65_000), replace(BASE[1], cents=55_000), *BASE[2:])


def open_db(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS snapshots (
            version INTEGER NOT NULL, policy_id TEXT NOT NULL, segment TEXT NOT NULL,
            cents INTEGER NOT NULL, territory TEXT, PRIMARY KEY (version, policy_id)
        );
        CREATE VIEW IF NOT EXISTS current_report AS
            SELECT * FROM snapshots WHERE version = (SELECT MAX(version) FROM snapshots);
        CREATE TABLE IF NOT EXISTS attempts (
            attempt INTEGER PRIMARY KEY, batch INTEGER NOT NULL, status TEXT NOT NULL,
            rows INTEGER NOT NULL, errors INTEGER NOT NULL, warnings INTEGER NOT NULL,
            mismatches INTEGER NOT NULL, alert TEXT, version INTEGER,
            published_rows INTEGER NOT NULL, published_cents INTEGER NOT NULL
        );
    """)
    return db


def publish(db, batch, records, interrupt):
    """Called with a write lock. Only a higher batch ID can advance the report."""
    previous = db.execute("SELECT MAX(version) FROM snapshots").fetchone()[0]
    if previous is not None and batch <= previous:
        stored = db.execute("""
            SELECT policy_id, segment, cents, territory FROM snapshots
            WHERE version = ? ORDER BY policy_id
        """, (batch,)).fetchall()
        if not stored:
            return "held", "stale_batch"
        if list(map(tuple, stored)) == sorted(records, key=lambda row: row[0]):
            return "skipped", None
        return "held", "batch_conflict"

    # Roll back just the attempted writes so we can persist the failure signal.
    db.execute("SAVEPOINT candidate")
    try:
        for record in records:
            db.execute("INSERT INTO snapshots VALUES (?, ?, ?, ?, ?)", (batch, *record))
            if interrupt:
                raise InterruptedError("Fault injected after the first insert")
    except (InterruptedError, sqlite3.IntegrityError) as exc:
        db.execute("ROLLBACK TO candidate")
        alert = "write_interrupted" if isinstance(exc, InterruptedError) else "snapshot_constraint"
        return "failed", alert
    finally:
        db.execute("RELEASE candidate")
    return "published", None


def run(db, batch, rows, *, interrupt=False):
    """One numbered input batch can have several independently logged attempts."""
    if type(batch) is not int or batch < 1:
        raise ValueError("Expected a positive integer batch ID")
    rows = tuple(rows)
    check = reference(rows)
    gaps = sum(group["actual"] != group["expected"] for group in check["groups"])
    with db:
        db.execute("BEGIN IMMEDIATE")
        if check["release"]:
            status, alert = publish(db, batch, [astuple(row) for row in rows], interrupt)
        else:
            status = "held"
            alert = "row_error" if check["errors"] else "segment_mismatch"
        snapshot = db.execute("""
            SELECT MAX(version), COUNT(*), COALESCE(SUM(cents), 0) FROM current_report
        """).fetchone()
        result = db.execute("""
            INSERT INTO attempts
                (batch, status, rows, errors, warnings, mismatches, alert,
                 version, published_rows, published_cents)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (batch, status, len(rows), check["errors"], check["warnings"], gaps,
              alert, *snapshot))
        return dict(db.execute("SELECT * FROM attempts WHERE attempt = ?",
                               (result.lastrowid,)).fetchone())


def drill(path):
    """Use a new connection for every attempt, including the final audit read."""
    for batch, rows, interrupt in [
        (1, PREVIOUS, False),
        (2, CASES["offset"], False),
        (2, CASES["clean"], True),
        (2, CASES["clean"], False),
        (2, CASES["clean"], False),
    ]:
        with closing(open_db(path)) as db:
            run(db, batch, rows, interrupt=interrupt)
    with closing(open_db(path)) as db:
        return [dict(row) for row in db.execute("SELECT * FROM attempts ORDER BY attempt")]


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        print(json.dumps(drill(Path(directory) / "report.db"), indent=2))
