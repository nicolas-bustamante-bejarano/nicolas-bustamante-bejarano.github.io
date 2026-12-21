"""Detect drift between posted timings and their medians or expected checks."""
import json
from pathlib import Path
from statistics import median
from policy_benchmark import EXPECTED, STRATEGIES


def verify(path):
    report = json.loads(path.read_text())
    if report["checks"] != EXPECTED or report["inputs"] != {"policies": 100000, "claims": 1000000}:
        raise AssertionError("Published results no longer match the benchmark fixture")
    samples = report["trials"]
    if len(samples) != 8 or report["warmups_per_strategy"] != 1:
        raise AssertionError("Expected four measured pairs after warm-up")
    for strategy in STRATEGIES:
        rows = [t for t in samples if t["strategy"] == strategy]
        if [t["round"] for t in rows] != [1, 2, 3, 4]:
            raise AssertionError("Missing or repeated trial")
        times = [t["elapsed_ms"] for t in rows]
        if min(times) <= 0 or round(median(times), 3) != report["median_ms"][strategy]:
            raise AssertionError((strategy, times))
    print(path.name, "verified checks and median runtimes", report["median_ms"])


if __name__ == "__main__":
    for name in ("databricks", "github"):
        verify(Path(__file__).with_name(name + ".json"))
