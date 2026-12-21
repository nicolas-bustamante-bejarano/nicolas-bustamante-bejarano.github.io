"""Exercise the real DQX rule engine without connecting to a workspace."""
from importlib.metadata import version
from unittest.mock import MagicMock

from databricks.labs.dqx.engine import DQEngine
from databricks.sdk import WorkspaceClient
from pyspark.sql import SparkSession

from quality import CASES, reference, spark_gate


def check(session):
    print(f"Apache Spark {session.version} / Databricks Labs DQX {version('databricks-labs-dqx')}")
    engine = DQEngine(MagicMock(spec=WorkspaceClient))
    for name, batch in CASES.items():
        actual = spark_gate(session, engine, batch)
        expected = reference(batch)
        if actual != expected:
            raise AssertionError((name, actual, expected))
        print(name, "matches reference", actual)


if __name__ == "__main__":
    spark = (SparkSession.builder.master("local[2]")
             .appName("DQXParity")
             .config("spark.ui.enabled", "false")
             .config("spark.ui.showConsoleProgress", "false")
             .config("spark.sql.shuffle.partitions", "4")
             .getOrCreate())
    try:
        check(spark)
    finally:
        spark.stop()
