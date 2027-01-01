# Token Usage Tracker

Know where your token budget went — before the weekly limit surprises you.

If you run LLM agents every day, the bill is rarely one big job. It is
hundreds of small runs, each re-sending a large context. This little tool
turns a plain CSV ledger of daily token counts into a report you can
actually act on: totals, the input/output ratio, a by-day table, and an
optional breakdown by category.

## Why it exists

In real usage, input tokens dominate output tokens by a wide margin —
context is re-sent on every turn. So the lever is not "write shorter
answers." It is run count × context size. This tracker makes that visible:

- Which days burned the most?
- Which category — chat, subagents, scheduled jobs — is climbing?
- Are always-on polling jobs quietly eating the budget? (Spoiler: they
  usually are. Event-driven hooks cost nothing while they wait.)

Check the trend early in the week, not when you hit 100%.

## Install

Python 3.10+, no dependencies — standard library only.

```bash
git clone https://github.com/nbeitelman1/token-usage-tracker.git
cd token-usage-tracker
```

## Usage

Your ledger is a CSV with this header:

```csv
date,input_tokens,output_tokens
2027-01-01,1200000,45000
```

Generate a report:

```bash
python3 token_usage.py --ledger example-ledger.csv
python3 token_usage.py --ledger path/to/your-ledger.csv --window 14 --output report.md
```

Add a category breakdown (optional CSV with
`date,category,input_tokens,output_tokens,runs`):

```bash
python3 token_usage.py --ledger example-ledger.csv --categories example-categories.csv
```

Try it with synthetic data — no real account data needed:

```bash
python3 token_usage.py --demo
python3 token_usage.py --help
```

You can also point at a default ledger with an environment variable:

```bash
export TOKEN_USAGE_LEDGER=path/to/your-ledger.csv
python3 token_usage.py
```

If you know your plan's weekly usage percentage, include it in the report:

```bash
python3 token_usage.py --ledger example-ledger.csv --weekly-limit-pct 42
```

## Where the numbers come from

Wherever you get them: your provider's usage export, your agent
framework's logs, or a database query you run yourself. Export one row
per day (and optionally per category), save it as CSV, and feed it in.
The tool itself reads no accounts, calls no APIs, and stores no
credentials — it only reads local files you supply.

## License

MIT — see [LICENSE](LICENSE).
