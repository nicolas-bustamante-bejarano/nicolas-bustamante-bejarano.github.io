# When should you group claims?

[Open the small policy demo](https://nicolas-bustamante-bejarano.github.io/policy-analytics/#demo) or inspect the [SQL fixture](../sql/policy.sql). This experiment compares **two correct queries**. A faster query that counts a premium twice would fail the benchmark.

| Strategy | Work at the logical join |
| --- | --- |
| `join_first` | Join individual claims, then group 1,050,000 rows by source and policy. Take one premium with `MAX` and sum payments. This requires one premium per policy for the reporting period. |
| `group_first` | Sum payments for the 50,000 policies with claims, then left join to all 100,000 policies. The join returns 100,000 rows. |

The fixture assigns 20 claims each to half the policies and leaves the other half without claims. Both sources reuse policy IDs. The audit checks the premium and payment against a formula for each key. Every run must return 100,000 policies, 50,000 without claims, $54,950,000 in premiums, $74,500,000 paid and zero allocation errors. All amounts are synthetic whole US dollars.

## Reproduce on local Spark

Use Java 17 and Python 3.12 in a fresh environment. From this directory, run the following commands.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install pyspark==4.0.1
.venv/bin/python -B policy_benchmark.py > result.json
```

## Run in a Databricks notebook

Import [policy_benchmark.py](policy_benchmark.py) as a [source notebook](https://docs.databricks.com/aws/en/notebooks/notebook-format). Select serverless notebook compute and run all cells. The notebook uses the supplied Spark session, generates its inputs with SQL and prints JSON. No tables, credentials or external downloads are needed. Save the output with the compute type and runtime details to document that particular run. The notebook label by itself does not identify the platform.

## Interpret a run

Each strategy gets one excluded warm-up followed by four recorded trials. The order flips each round. The timer spans SQL submission through collection of one audit row, including generated inputs, planning and all checks. Raw milliseconds and per-strategy medians appear in the output alongside Spark and Python versions. Session startup and storage I/O are outside the measurement.

The join counts describe logical cardinality. Spark may change the physical plan. Compare paired times within one run. CPU availability, runtime caching, skew and claims per policy can change the result. Local timings cannot establish a Databricks speedup or project a production cost saving.

## Recorded runs on December 21, 2026

I ran the [same notebook](https://github.com/nicolas-bustamante-bejarano/nicolas-bustamante-bejarano.github.io/blob/286f559a04b45ac3649f9cd756b1a5cb3c8e9603/examples/spark/policy_benchmark.py) in my Databricks Free Edition workspace and on a [GitHub Actions runner](https://github.com/nicolas-bustamante-bejarano/nicolas-bustamante-bejarano.github.io/actions/runs/50797699657). Each JSON file preserves the printed notebook or runner result. All records are generated in the query.

| Environment | Join first, median | Group first, median | Faster trials for grouping first |
| --- | ---: | ---: | ---: |
| [Databricks serverless, Spark 4.2.0](databricks.json) | 803.911 ms | 771.646 ms | 3 of 4 |
| [GitHub, Spark 4.0.1 on two local threads](github.json) | 754.404 ms | 455.651 ms | 4 of 4 |

Databricks had a modest median difference of about 32 ms. Grouping first was slower in the first pair. I prefer the explicit one-row-per-policy model for readability and would test more skewed workloads and actual storage reads before estimating any cost reduction. Run `python3 -B check_results.py` in this folder to verify that the stored trial data agrees with the reported medians and checks.
