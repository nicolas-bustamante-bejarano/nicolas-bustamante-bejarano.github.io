# Nicolas Bustamante · Data Engineer

[Portfolio](https://nicolas-bustamante-bejarano.github.io/) · [Résumé](https://nicolas-bustamante-bejarano.github.io/Nicolas_Bustamante_Resume.pdf) · [LinkedIn](https://www.linkedin.com/in/nicolas-bustamante-0443201a1/)

I work on Databricks pipelines, SQL data models and data quality at Zurich Canada. I built the Databricks Labs DQX framework our team uses across all our pipelines. The public examples use sample data and contain no employer datasets or code.

## [How I work](https://nicolas-bustamante-bejarano.github.io/approach/)

I work directly with stakeholders to set scope and write requirements. I lead the design and build, then own incident response and recovery. Two public examples show how I check the results.

- [AI-assisted SQL review](examples/ai/) checks three queries against policy-level expectations. Only grouping claims first works across all three datasets.
- [Policy history](examples/sql/history.sql) demonstrates how selecting only the latest record can drop earlier locations. [Regression tests](examples/sql/test_history.py) cover year completeness, multiple locations, reused IDs and corrections.

## [Pipeline tests and benchmarks](https://nicolas-bustamante-bejarano.github.io/engineering/)

On Databricks Free Edition, I measured a median of 804 ms for joining first and 772 ms for grouping first. The gap was small and one trial reversed the result. [Recorded trials](examples/spark/databricks.json) · [Method](examples/spark/README.md)

The [GitHub Actions workflow](.github/workflows/portfolio.yml) validates Python, SQL, recovery logs, saved timings and site links. It compiles the [Azure storage template](examples/azure/), runs Spark and checks DQX against the reference implementation. A successful main run publishes the tested portfolio to Pages. [Inspect the runs](https://github.com/nicolas-bustamante-bejarano/nicolas-bustamante-bejarano.github.io/actions/workflows/portfolio.yml).

## Engineering examples

| Example | What to inspect | Code and tests |
| --- | --- | --- |
| [Data quality](https://nicolas-bustamante-bejarano.github.io/dqx/#demo) | Two segment errors cancel out in the overall premium. | [DQX and Python](examples/dqx/quality.py) · [Reference tests](examples/dqx/test_quality.py) |
| [Failure recovery](examples/dqx/RECOVERY.md) | Keep the last good snapshot through a held batch, interrupted write and retry. | [Publication logic](examples/dqx/recovery.py) · [Failure tests](examples/dqx/test_recovery.py) |
| [Spark SQL benchmark](examples/spark/) | Check two join strategies on 100,000 policies and 1,000,000 claims. | [Databricks source notebook](examples/spark/policy_benchmark.py) |
| [Policy analytics](https://nicolas-bustamante-bejarano.github.io/policy-analytics/#demo) | Joining claims to policies can inflate premiums. | [SQL with six checks](examples/sql/policy.sql) |
| [FleetPlan](https://nicolas-bustamante-bejarano.github.io/fleetplan/#demo) | Reload trips without duplicates while preserving revised releases. | [SQL with six checks](examples/sql/fleetplan.sql) |
| [Market replay](https://nicolas-bustamante-bejarano.github.io/market-replay/#demo) | Exclude unfinished intervals from entry calculations. | [Service](https://github.com/nicolas-bustamante-bejarano/bybit-trading-copilot) · [Tests](https://github.com/nicolas-bustamante-bejarano/bybit-trading-copilot/blob/418280028b336ca935d89e5cca5ed2a74ccd10f7/tests/test_trade_replay.py#L31-L71) |

### Run locally

Use Python 3.10 or newer and a recent SQLite CLI. From the repository root run

```sh
python3 -B -m unittest discover -s examples/dqx -v
python3 -B -m unittest discover -s examples/sql -v
python3 -B -m unittest discover -s examples/ai -v
python3 -B examples/dqx/recovery.py
python3 -B examples/verify_site.py
sqlite3 -bail :memory: < examples/sql/policy.sql
sqlite3 -bail :memory: < examples/sql/fleetplan.sql
```

The quality demo shows the output of the local Python reference. The [DQX integration check](examples/dqx/README.md) supports standalone Spark and Databricks. See [Spark benchmark methods](examples/spark/README.md) for the timing protocol and limitations.

## Additional work

[Zero-commission monitoring](https://nicolas-bustamante-bejarano.github.io/commission-control/) · [PortfolioIQ](https://nicolas-bustamante-bejarano.github.io/portfolioiq/#demo) · [Retail assortment](https://nicolas-bustamante-bejarano.github.io/retail-assortment/#demo) · [Almacén Bustamante](https://nicolas-bustamante-bejarano.github.io/almacen-bustamante/) · [Rivenbrook Prints](https://nicolas-bustamante-bejarano.github.io/rivenbrook/)

Static HTML, CSS and JavaScript hosted on GitHub Pages. Cover images are illustrations. Run `python3 -m http.server 8000` at the repository root to preview the site locally.
