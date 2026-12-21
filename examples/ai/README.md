# How I check an AI-assisted SQL answer

**What is the total premium for all policies, and how much did we pay in claims?**

I start by defining the answer with the person asking. For this example, each policy contributes its premium once for the reporting period. Every payment counts, and policies without claims stay in the result. Two systems can use the same policy number, so the key includes both the source and the policy ID.

## Agree on expected results

These sample amounts are whole dollars. I set the expected totals for each policy independently of the [candidate queries](candidates.sql).

| Source | Policy | Premium | Claims paid |
| --- | ---: | ---: | ---: |
| A | 101 | $800 | $200 + $175 |
| A | 102 | $500 | $0 |
| B | 101 | $500 | $125 |
| **Total** | | **$1,800** | **$500** |

## Try to break the answer

| Change to the [sample data](../sql/policy.sql) | Direct join | SUM(DISTINCT premium) | Group claims first | Claims paid |
| --- | ---: | ---: | ---: | ---: |
| Original records | $2,600 | $1,300 | **$1,800** | $500 |
| Remove the $175 claim | **$1,800** | $1,300 | **$1,800** | $325 |
| Raise B-101’s premium to $600 | $2,700 | **$1,900** | **$1,900** | $500 |

The direct join repeats an $800 premium when one policy has two claims. Summing distinct amounts loses a $500 premium when two policies cost the same. Each shortcut happens to work on one variation. Grouping claims by source and policy before joining passes all three.

The [evaluator](evaluate.py) checks both totals and every policy separately. One test moves a payment between sources. The portfolio still balances, but the policy checks catch the error.

## Reproduce

From the repository root, use Python 3.10 or later with its built-in SQLite support.

```sh
python3 -B examples/ai/evaluate.py
python3 -B -m unittest discover -s examples/ai -v
```

The tests compare the generated report with [results.json](results.json). This is a fixed SQL acceptance test using sample records. It calls no AI service and measures neither model accuracy nor any production system.
