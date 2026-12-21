# Recover a financial report after a failed write

A reader should always see the last complete report. This drill checks whether a failed batch can change even one published row. It runs the [Python reference checks](quality.py) against synthetic data and writes the results to a local SQLite database.

## Reproduce the drill

From the repository root, use Python 3.10 or newer. The standard library is sufficient.

```sh
cd examples/dqx
python3 -B recovery.py
python3 -B -m unittest -v test_recovery
```

The [script](recovery.py) opens a new database connection for each attempt. It then reconnects to read the audit history, prints five JSON records and removes the temporary database. The [six tests](test_recovery.py) also cover a missing policy ID, duplicate keys, a failed audit write and replaying an old batch.

| Attempt | Input | Decision | Report readers see |
| --- | --- | --- | --- |
| 1 | Previous snapshot | Publish batch 1 | Version 1 |
| 2 | Auto is $250 over and Home is $250 under | Hold batch 2 and flag both segments | Version 1 |
| 3 | Corrected batch 2 with an interruption after the first insert | Roll back the partial write and record the failure | Version 1 |
| 4 | Retry the same corrected records | Commit batch 2 and its audit entry together | Version 2 |
| 5 | Replay batch 2 | Skip the duplicate and log the attempt | Version 2 |

Both versions contain four policies totaling $2,500. The two Auto records change from $650 and $550 to $700 and $500. The tests check the rows individually because matching totals alone would miss a partial or stale update.

## How publication works

Each batch is a complete snapshot with a positive, increasing ID. Each policy occurs once per snapshot. The writer acquires a SQLite write lock before checking the current version. The `current_report` view selects the largest committed version. Readers on separate connections keep the old view until commit.

A savepoint lets the writer discard partial rows and still commit a failure record. If the audit insert itself fails, the outer transaction rolls back the whole publication. An identical replay in any row order adds only an audit record. A changed input for an already published ID requires a fresh batch ID.

## Inspect the alerts

To keep a database for inspection, call `drill(path)` with a fresh path. Run this query against that database.

```sql
SELECT attempt, batch, alert, errors, warnings, mismatches, version
FROM attempts
WHERE alert IS NOT NULL
ORDER BY attempt;
```

| Alert | Response |
| --- | --- |
| `segment_mismatch` or `row_error` | Check the source against independent segment controls. Fix the records before retrying. |
| `write_interrupted` | Verify the visible version. Retry the same corrected snapshot under its original ID. |
| `snapshot_constraint` | Check for duplicate policy keys or missing required fields. |
| `batch_conflict` or `stale_batch` | Verify the source version and batch order before assigning a new ID. |

The alert field records an event locally. No notification leaves the machine. A later successful publication for the same batch shows recovery. This exercise injects a handled exception. A process crash before commit could leave no attempt record, so an external scheduler would need to detect missing completions. Distributed storage and Databricks execution are outside this drill.
