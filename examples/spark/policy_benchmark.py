# Databricks notebook source
# MAGIC %md
# MAGIC # Policy premiums and claims
# MAGIC How much work can we save by grouping claims before joining?
# MAGIC Run all cells with the provided Spark session, or run the same file with Python.
# MAGIC The query generates all rows in memory and reads no workspace data.

# COMMAND ----------

import json
import platform
import statistics
import time
from datetime import datetime, timezone


# Each key pairs a source and policy ID. Only the first 25,000 IDs
# per source have claims. Each of those policies has exactly 20.
INPUTS = """
WITH policies AS (
    SELECT IF(id % 2 = 0, 'A', 'B') AS source,
           (id DIV 2) + 1 AS policy_id,
           500 + id % 100 AS premium
    FROM range(100000)
), claims AS (
    SELECT IF(id % 2 = 0, 'A', 'B') AS source,
           ((id % 50000) DIV 2) + 1 AS policy_id,
           25 + id % 100 AS paid
    FROM range(1000000)
),
"""

STRATEGIES = {
    "join_first": """
        totals AS (
            SELECT source, policy_id, MAX(premium) AS premium,
                   COALESCE(SUM(paid), 0) AS paid
            FROM policies LEFT JOIN claims USING (source, policy_id)
            GROUP BY source, policy_id
        )
    """,
    "group_first": """
        payments AS (
            SELECT source, policy_id, SUM(paid) AS paid
            FROM claims GROUP BY source, policy_id
        ), totals AS (
            SELECT source, policy_id, premium, COALESCE(paid, 0) AS paid
            FROM policies LEFT JOIN payments USING (source, policy_id)
        )
    """,
}

# Check the allocation as well as the totals. Invert the source/ID encoding
# to compute the expected premium and payment independently on every row.
AUDIT = """
, indexed AS (
    SELECT *, (2 * (policy_id - 1) + IF(source = 'A', 0, 1)) % 100 AS slot
    FROM totals
)
SELECT COUNT(*) AS policies, SUM(premium) AS premium_usd, SUM(paid) AS paid_usd,
       SUM(IF(paid = 0, 1, 0)) AS without_claims,
       SUM(IF(premium = 500 + slot AND
              paid = IF(policy_id <= 25000, 20 * (25 + slot), 0), 0, 1))
           AS allocation_errors
FROM indexed
"""

EXPECTED = {
    "policies": 100_000,
    "premium_usd": 54_950_000,
    "paid_usd": 74_500_000,
    "without_claims": 50_000,
    "allocation_errors": 0,
}


def benchmark(session, environment):
    """Run balanced pairs in a single session. Only one audit row reaches Python."""
    trials = []
    names = list(STRATEGIES)
    for index in range(5):
        for name in (names if index % 2 == 0 else names[::-1]):
            sql = INPUTS + STRATEGIES[name] + AUDIT
            start = time.perf_counter_ns()
            result = session.sql(sql).collect()[0].asDict()
            elapsed = (time.perf_counter_ns() - start) / 1_000_000
            if result != EXPECTED:
                raise AssertionError((name, index, result, EXPECTED))
            if index:
                trials.append({"round": index, "strategy": name, "elapsed_ms": round(elapsed, 3)})
    return {
        "environment": environment,
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "spark_version": session.version,
        "python_version": platform.python_version(),
        "inputs": {"policies": 100_000, "claims": 1_000_000},
        "checks": result,
        "warmups_per_strategy": 1,
        "trials": trials,
        "median_ms": {
            name: round(statistics.median(t["elapsed_ms"] for t in trials
                                         if t["strategy"] == name), 3)
            for name in names
        },
        "limitations": [
            "Wall time covers Spark SQL planning, synthetic generation, join, aggregation, audit and collection.",
            "Session start, external storage and production ingestion are excluded.",
            "No explicit caching. Optimizer, warm state, platform caching and available resources can affect timings.",
            "Small balanced fixture with fixed claim counts. No production speedup is inferred.",
        ],
    }


def run_local():
    from pyspark.sql import SparkSession

    session = (SparkSession.builder.master("local[2]")
               .appName("PolicyJoinBenchmark")
               .config("spark.sql.shuffle.partitions", "4")
               .config("spark.ui.enabled", "false")
               .config("spark.ui.showConsoleProgress", "false")
               .getOrCreate())
    try:
        return benchmark(session, "Apache Spark local[2], 4 shuffle partitions configured")
    finally:
        session.stop()


# COMMAND ----------

if __name__ == "__main__":
    if "spark" in globals():
        report = benchmark(spark, "Notebook with supplied Spark session")
    else:
        report = run_local()
    print(json.dumps(report, indent=2))
