"""Terminal commands for the pandas analysis (Release 2).

    python -m budget_manager analyze FILE [--month YYYY-MM] [--category NAME]
    python -m budget_manager export  FILE [--out-dir DIR] [--month ...] [--category ...]
    python -m budget_manager check   FILE

Running `python -m budget_manager` with no command opens the Release 1 menu.
"""
from __future__ import annotations

import argparse
import sys

import pandas as pd

from .analysis import category_ranking, filter_transactions, monthly_summary, overview
from .data_quality import DataQualityError, load_transactions_frame
from .export import export_reports


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m budget_manager",
                                     description="Analyse a transaction CSV with pandas.")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="only report invalid rows")
    check.add_argument("file")

    for name, text in (("analyze", "print overview, monthly summary and category ranking"),
                       ("export", "write monthly_summary.csv and category_ranking.csv")):
        command = commands.add_parser(name, help=text)
        command.add_argument("file")
        command.add_argument("--month", help="only this year-month, e.g. 2026-10")
        command.add_argument("--category", help="only this category, e.g. food")
        if name == "export":
            command.add_argument("--out-dir", default="exports",
                                 help="folder for the CSV reports (default: exports)")
    return parser


def _show(title: str, table: pd.DataFrame) -> None:
    print(f"\n== {title} ==")
    if table.empty:
        print("(no rows)")
    else:
        print(table.to_string(index=False, na_rep="N/A", float_format="{:.2f}".format))


def _report_invalid(invalid: pd.DataFrame, total: int) -> None:
    print(f"Rows read: {total} | valid: {total - len(invalid)} | invalid: {len(invalid)}")
    if not invalid.empty:
        print("Invalid rows are excluded from every calculation (the file is not changed):")
        for row in invalid.itertuples(index=False):
            print(f"  line {row.line} (id {row.id}): {row.reason}")


def run(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    try:
        valid, invalid = load_transactions_frame(args.file)
    except DataQualityError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    _report_invalid(invalid, len(valid) + len(invalid))
    if args.command == "check":
        return 0 if invalid.empty else 2
    if valid.empty:
        print("Error: no valid transactions to analyse.", file=sys.stderr)
        return 1

    try:
        selected = filter_transactions(valid, args.month, args.category)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if args.month or args.category:
        print(f"Filter: month={args.month or 'all'}, category={args.category or 'all'} "
              f"-> {len(selected)} transaction(s)")
        if selected.empty:
            print("No transactions match this filter.")
            return 0

    monthly, ranking = monthly_summary(selected), category_ranking(selected)
    if args.command == "analyze":
        if args.month or args.category:
            shown = selected.assign(date=selected["date"].dt.strftime("%Y-%m-%d"))
            _show("Filtered transactions", shown)
        _show("Overview (per currency)", overview(selected))
        _show("Monthly summary", monthly)
        _show("Expense ranking and share (denominator: total expenses of that "
              "currency in the selection)", ranking)
        return 0

    try:
        written = export_reports(monthly, ranking, invalid, args.out_dir, args.file)
    except (OSError, ValueError) as error:
        print(f"Error: could not export reports: {error}", file=sys.stderr)
        return 1
    for path in written:
        print(f"Wrote {path}")
    return 0
