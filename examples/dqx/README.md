# Financial reporting checks with Databricks Labs DQX

The four examples use invented policy records and integer cents. This is a portfolio exercise with a local reference implementation and a separate Spark implementation. It contains no production code, data or configuration.

## Run the reference locally

From the root of this repository, use Python 3.10 or newer.

```sh
cd examples/dqx
python3 -m unittest -v
python3 quality.py
```

The first command after changing directories checks nine cases. The second prints the reference results used in the portfolio. The reference uses only the Python standard library.

| Fixture | What to expect |
| --- | --- |
| offset | Hold the report. Auto is $250 over and Home is $250 under even though the total matches. |
| missing | Exclude a record with no policy key and block the batch. |
| warn | Flag a missing optional territory. Keep that record in the totals exactly once. |
| clean | All checks pass, so the example allows publication. |

## Try the Spark implementation

The Spark integration has **not been run in a Databricks workspace**. To perform the integration check, place `quality.py` alongside a notebook in a compatible Databricks environment. Install `databricks-labs-dqx==0.17.2` on that environment. Use an existing Spark session with standard workspace authentication.

```python
from quality import verify_spark
print(verify_spark(spark))
```

This compares all four sample results against the reference. Neither implementation writes a table or publishes a report.

## Decisions and limits

- The typed input schema requires the segment and the integer amount. The example assumes a single currency, a single reporting period and independently supplied segment totals.
- DQX annotates rows with errors and warnings. An error excludes the row and blocks this batch. A warning is counted independently. A warning on an otherwise valid row leaves the row in the total exactly once.
- The Spark comparison uses a full outer join to keep groups missing from either side visible. A missing group and a recorded zero are different outcomes.
- Aggregate reconciliation alone cannot catch two opposite errors within one group. A production system would also need stable transaction keys, source-level duplication and completeness checks, access controls and an atomic publication mechanism.

[Applying quality checks](https://databrickslabs.github.io/dqx/docs/guide/quality_checks_apply/) · [DQX check reference](https://databrickslabs.github.io/dqx/docs/reference/quality_checks/)
