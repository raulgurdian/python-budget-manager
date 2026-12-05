"""pandas summaries of VALID transactions (see data_quality.py).

Rule used everywhere: group by currency first, so EUR and USD are never
added together. Functions return new DataFrames and never print.
"""
from __future__ import annotations

import re

import pandas as pd

from .validation import CATEGORIES


def _with_income_expense(valid: pd.DataFrame) -> pd.DataFrame:
    """Copy with derived columns: income and expense amounts (0 when not that kind)."""
    return valid.assign(
        month=valid["date"].dt.to_period("M").astype(str),  # "2026-09": year AND month
        income=valid["amount"].where(valid["kind"] == "income", 0.0),
        expense=valid["amount"].where(valid["kind"] == "expense", 0.0),
    )


def filter_transactions(valid: pd.DataFrame, month: str | None = None,
                        category: str | None = None) -> pd.DataFrame:
    """Keep rows from one year-month (YYYY-MM) and/or one category."""
    if month is not None and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise ValueError(f"month must use YYYY-MM format, e.g. 2026-10 (got {month!r}).")
    if category is not None and category not in CATEGORIES:
        raise ValueError(f"category must be one of: {', '.join(sorted(CATEGORIES))}.")

    mask = pd.Series(True, index=valid.index)
    if month is not None:
        mask &= valid["date"].dt.to_period("M").astype(str) == month
    if category is not None:
        mask &= valid["category"] == category
    return valid.loc[mask].copy()


def overview(valid: pd.DataFrame) -> pd.DataFrame:
    """One row per currency: transactions, income, expenses, balance."""
    table = (_with_income_expense(valid)
             .groupby("currency", as_index=False)
             .agg(transactions=("id", "size"), income=("income", "sum"),
                  expenses=("expense", "sum")))
    table["balance"] = table["income"] - table["expenses"]
    return table.round(2)


def monthly_summary(valid: pd.DataFrame) -> pd.DataFrame:
    """One row per currency and year-month: income, expenses, balance."""
    table = (_with_income_expense(valid)
             .groupby(["currency", "month"], as_index=False)
             .agg(transactions=("id", "size"), income=("income", "sum"),
                  expenses=("expense", "sum")))
    table["balance"] = table["income"] - table["expenses"]
    return table.sort_values(["currency", "month"]).reset_index(drop=True).round(2)


def category_ranking(valid: pd.DataFrame) -> pd.DataFrame:
    """Expense total per category, highest first within each currency, plus
    each category's share of that currency's total expenses.

    Denominator: total expenses of the SAME currency in the SAME (possibly
    filtered) data. A currency with zero expenses gets one row
    '(no expenses)' whose share is N/A (NaN) instead of dividing by zero.
    """
    expenses = valid.loc[valid["kind"] == "expense"]
    table = (expenses.groupby(["currency", "category"], as_index=False)
             .agg(total_expense=("amount", "sum")))

    no_expense = sorted(set(valid["currency"]) - set(table["currency"]))
    if no_expense:
        empty_rows = pd.DataFrame({"currency": no_expense, "category": "(no expenses)",
                                   "total_expense": 0.0})
        table = pd.concat([table, empty_rows], ignore_index=True)

    denominator = table.groupby("currency")["total_expense"].transform("sum")
    table["currency_total_expense"] = denominator
    # Explicit guard: a 0 denominator becomes NaN, so the share is NaN (shown as N/A).
    # (pandas would also give NaN for 0.0/0.0 instead of raising ZeroDivisionError,
    # but writing the rule out makes the intent visible.)
    table["share_pct"] = 100 * table["total_expense"] / denominator.where(denominator > 0)
    table = table.sort_values(["currency", "total_expense"], ascending=[True, False])
    table.insert(2, "rank", table.groupby("currency").cumcount() + 1)
    return table.reset_index(drop=True).round(2)
