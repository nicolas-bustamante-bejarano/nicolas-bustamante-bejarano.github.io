"""Illustrative batch gate using fictional records. No tables are read or written.

python3 quality.py                     # standard-library reference
In Databricks with the DQX library installed, call verify_spark(spark).
The site shows the reference output. It never starts Spark in a browser.
"""
import json
from collections import Counter
from dataclasses import asdict, dataclass, replace


@dataclass(frozen=True)
class Booking:
    policy_id: str | None
    segment: str
    cents: int
    territory: str | None


# Segment and cents are required by the ingestion schema. All money uses cents.
BALANCES = {"Auto": 120_000, "Home": 80_000, "Marine": 50_000}
BASE = (
    Booking("A1", "Auto", 70_000, "East"),
    Booking("A2", "Auto", 50_000, "West"),
    Booking("H1", "Home", 80_000, "West"),
    Booking("M1", "Marine", 50_000, "East"),
)
CASES = {
    "offset": (replace(BASE[0], cents=95_000), BASE[1],
               replace(BASE[2], cents=55_000), BASE[3]),
    "missing": (replace(BASE[0], policy_id=None), *BASE[1:]),
    "warn": (*BASE[:3], replace(BASE[3], territory=None)),
    "clean": BASE,
}

# DQX checks a row. The decision to hold a complete batch is a separate policy.
CHECKS = [
    {"name": "policy_key_required", "criticality": "error",
     "check": {"function": "is_not_null_and_not_empty",
               "arguments": {"column": "policy_id", "trim_strings": True}}},
    {"name": "territory_missing", "criticality": "warn",
     "check": {"function": "is_not_null",
               "arguments": {"column": "territory"}}},
]


def outcome(errors, warnings, differences):
    """Count warnings separately. A warning-only record stays eligible."""
    return {
        "errors": errors,
        "warnings": warnings,
        "groups": differences,
        "release": bool(differences) and not errors and all(
            g["actual"] is not None and g["actual"] == g["expected"]
            for g in differences
        ),
    }


def reference(batch, balances=BALANCES):
    """Dependency-free reference semantics for the typed example inputs."""
    totals = Counter()
    errors = warnings = 0
    for row in batch:
        warnings += int(row.territory is None)
        if row.policy_id is None or not row.policy_id.strip(" "):
            errors += 1
            continue
        totals[row.segment] += row.cents
    # Test both sides, including an entirely missing expected segment.
    groups = [
        {"segment": key, "actual": totals.get(key), "expected": balances.get(key)}
        for key in sorted(totals.keys() | balances.keys())
    ]
    return outcome(errors, warnings, groups)


def spark_gate(spark, engine, batch, balances=BALANCES):
    """Independent Spark implementation. Collect only the small summary here."""
    from pyspark.sql import functions as F
    from pyspark.sql.types import LongType, StringType, StructField, StructType

    schema = StructType([StructField("policy_id", StringType(), True),
                         StructField("segment", StringType(), False),
                         StructField("cents", LongType(), False),
                         StructField("territory", StringType(), True)])
    raw = spark.createDataFrame([asdict(r) for r in batch], schema)
    expected = spark.createDataFrame(list(balances.items()),
                                     "segment string, expected long")
    checked = engine.apply_checks_by_metadata(raw, CHECKS)
    # An empty or null result array means the row passed that level.
    checked = (checked.withColumn("reject", F.coalesce(F.size("_errors") > 0, F.lit(False)))
               .withColumn("warn", F.coalesce(F.size("_warnings") > 0, F.lit(False))))
    stats = checked.agg(
        F.count(F.when(F.col("reject"), 1)).alias("errors"),
        F.count(F.when(F.col("warn"), 1)).alias("warnings"),
    ).first()
    actual = (checked.where(~F.col("reject")).groupBy("segment")
              .agg(F.sum("cents").alias("actual")))
    comparison = actual.join(expected, "segment", "full_outer").orderBy("segment")
    return outcome(stats.errors, stats.warnings, [r.asDict() for r in comparison.collect()])


def verify_spark(spark):
    """Integration check to run in a configured Databricks environment."""
    from databricks.labs.dqx.engine import DQEngine
    from databricks.sdk import WorkspaceClient

    engine = DQEngine(WorkspaceClient())
    for name, rows in CASES.items():
        result = spark_gate(spark, engine, rows)
        if result != reference(rows):
            raise AssertionError((name, result, reference(rows)))
    return "Spark and reference outputs agree on all four examples."


if __name__ == "__main__":
    print(json.dumps({key: reference(rows) for key, rows in CASES.items()}, indent=2))
