# Nicolas Bustamante · Data Engineer

[Portfolio](https://nicolas-bustamante-bejarano.github.io/) · [Résumé](https://nicolas-bustamante-bejarano.github.io/Nicolas_Bustamante_Resume.pdf) · [LinkedIn](https://www.linkedin.com/in/nicolas-bustamante-0443201a1/)

I work on Databricks pipelines, SQL data models and data quality at Zurich Canada. These examples use invented data and contain no employer datasets or code.

## Engineering examples

| Example | What to inspect | Code and tests |
| --- | --- | --- |
| [Data quality](https://nicolas-bustamante-bejarano.github.io/dqx/#demo) | Two segment errors cancel out in the overall premium. | [DQX and Python](examples/dqx/quality.py) · [Reference tests](examples/dqx/test_quality.py) |
| [Policy analytics](https://nicolas-bustamante-bejarano.github.io/policy-analytics/#demo) | Joining claims to policies can inflate premiums. | [SQL with six checks](examples/sql/policy.sql) |
| [FleetPlan](https://nicolas-bustamante-bejarano.github.io/fleetplan/#demo) | Reload trips without duplicates while preserving revised releases. | [SQL with six checks](examples/sql/fleetplan.sql) |
| [Market replay](https://nicolas-bustamante-bejarano.github.io/market-replay/#demo) | Exclude unfinished intervals from entry calculations. | [Service](https://github.com/nicolas-bustamante-bejarano/bybit-trading-copilot) · [Tests](https://github.com/nicolas-bustamante-bejarano/bybit-trading-copilot/blob/418280028b336ca935d89e5cca5ed2a74ccd10f7/tests/test_trade_replay.py#L31-L71) |

### Run locally

Use Python 3.10 or newer and a recent SQLite CLI. From the repository root run

```sh
python3 -B -m unittest discover -s examples/dqx -v
python3 -B examples/dqx/quality.py
sqlite3 -bail :memory: < examples/sql/policy.sql
sqlite3 -bail :memory: < examples/sql/fleetplan.sql
```

The quality demo shows the output of the local Python reference. The separate [Spark integration check](examples/dqx/README.md) requires a compatible Databricks environment and has not been run in a workspace.

## Additional work

[Zero-commission monitoring](https://nicolas-bustamante-bejarano.github.io/commission-control/) · [PortfolioIQ](https://nicolas-bustamante-bejarano.github.io/portfolioiq/#demo) · [Retail assortment](https://nicolas-bustamante-bejarano.github.io/retail-assortment/#demo) · [Almacén Bustamante](https://nicolas-bustamante-bejarano.github.io/almacen-bustamante/) · [Rivenbrook Prints](https://nicolas-bustamante-bejarano.github.io/rivenbrook/)

Static HTML, CSS and JavaScript hosted on GitHub Pages. Cover images are illustrations. Run `python3 -m http.server 8000` at the repository root to preview the site locally.
