#!/usr/bin/env python3
"""Token Usage Tracker — know where your token budget went.

Reads a simple CSV ledger of daily token counts and turns it into a
readable Markdown report: totals, input/output ratio, daily averages,
and a rolling window. Optionally breaks usage down by category.

Ledger format (CSV, header required):
    date,input_tokens,output_tokens
    2027-01-01,1200000,45000

Category format (optional CSV):
    date,category,input_tokens,output_tokens,runs
    2027-01-01,chat,900000,30000,42

No account IDs, API keys, or credentials are read or stored.
All inputs are local files you supply. Configure paths via CLI flags
or the TOKEN_USAGE_LEDGER environment variable.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path


def fmt(n: float) -> str:
    if n >= 1_000_000_000:
        return f"{n/1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return f"{int(n)}"


def load_ledger(path: Path) -> list[dict]:
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append({
                "date": row["date"].strip(),
                "input": int(row["input_tokens"]),
                "output": int(row["output_tokens"]),
            })
    rows.sort(key=lambda r: r["date"])
    return rows


def load_categories(path: Path) -> list[dict]:
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append({
                "date": row["date"].strip(),
                "category": row["category"].strip(),
                "input": int(row["input_tokens"]),
                "output": int(row["output_tokens"]),
                "runs": int(row.get("runs") or 0),
            })
    return rows


def demo_rows(days: int = 7) -> list[dict]:
    """Synthetic data so you can try the tool with no real usage data."""
    base = date(2027, 1, 1)
    rows = []
    for i in range(days):
        d = base - timedelta(days=days - 1 - i)
        rows.append({"date": d.isoformat(), "input": 1_200_000 + i * 180_000, "output": 48_000 + i * 3_000})
    return rows


def build_report(rows: list[dict], categories: list[dict] | None, window: int, weekly_limit_pct: float | None) -> str:
    total_in = sum(r["input"] for r in rows)
    total_out = sum(r["output"] for r in rows)
    ratio = (total_in / total_out) if total_out else 0
    days = len(rows)
    lines = [
        "# Token Usage Report",
        "",
        f"Window: last {min(window, days)} day(s) shown from {days} day(s) of ledger data.",
        "",
        "## Totals",
        "",
        f"- Input tokens: {fmt(total_in)} ({total_in:,})",
        f"- Output tokens: {fmt(total_out)} ({total_out:,})",
        f"- Input : output ratio: {ratio:.0f} : 1" if ratio else "- Input : output ratio: n/a",
        f"- Average input / day: {fmt(total_in/days) if days else '0'}",
        "",
        "Input tokens usually dominate because context is re-sent on every turn.",
        "That means run count times context size is the lever that moves the total.",
        "",
    ]
    if weekly_limit_pct is not None:
        lines += [f"Weekly limit used: {weekly_limit_pct:.0f}% (supplied by you via --weekly-limit-pct).", ""]
    lines += ["## By day", "", "| Date | Input | Output |", "|---|---:|---:|"]
    for r in rows[-window:]:
        lines.append(f"| {r['date']} | {fmt(r['input'])} | {fmt(r['output'])} |")
    lines.append("")
    if categories:
        agg: dict[str, dict] = defaultdict(lambda: {"input": 0, "output": 0, "runs": 0})
        for c in categories:
            agg[c["category"]]["input"] += c["input"]
            agg[c["category"]]["output"] += c["output"]
            agg[c["category"]]["runs"] += c["runs"]
        lines += ["## By category (input tokens)", "", "| Category | Input | Runs |", "|---|---:|---:|"]
        for name, v in sorted(agg.items(), key=lambda kv: kv[1]["input"], reverse=True):
            lines.append(f"| {name} | {fmt(v['input'])} | {v['runs']} |")
        lines.append("")
    lines += [
        "## How to read this",
        "",
        "- \"What's using the most\" = sort by input tokens.",
        "- Watch the daily trend before the weekly limit surprises you.",
        "- Convert always-on polling jobs to event-driven hooks where you can;",
        "  idle checks that burn tokens every interval add up fast.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="token-usage-tracker", description="Track LLM token usage from a local CSV ledger.")
    p.add_argument("--ledger", default=os.environ.get("TOKEN_USAGE_LEDGER"), help="Path to ledger CSV (or set TOKEN_USAGE_LEDGER)")
    p.add_argument("--categories", default=None, help="Optional category CSV")
    p.add_argument("--window", type=int, default=7, help="Days to show in the by-day table (default: 7)")
    p.add_argument("--weekly-limit-pct", type=float, default=None, help="Weekly limit percent used, if you know it")
    p.add_argument("--demo", action="store_true", help="Run on synthetic demo data (no real account data needed)")
    p.add_argument("--output", default=None, help="Write report to this file instead of stdout")
    args = p.parse_args(argv)

    if args.demo:
        rows = demo_rows()
    elif args.ledger:
        rows = load_ledger(Path(args.ledger))
    else:
        p.error("provide --ledger PATH or --demo")
        return 2
    cats = load_categories(Path(args.categories)) if args.categories else None
    report = build_report(rows, cats, args.window, args.weekly_limit_pct)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
