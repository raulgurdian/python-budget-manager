"""Load a transaction CSV with pandas and separate valid from invalid rows.

Nothing here edits the original file: we read it, check it, and return
new DataFrames. Ambiguous values are reported, never silently "fixed".
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .models import FIELDNAMES
from .validation import CATEGORIES, CURRENCIES, KINDS


class DataQualityError(Exception):
    """The file cannot be analysed at all (missing, empty, wrong columns)."""


def load_raw(path: str | Path) -> pd.DataFrame:
    """Read the CSV as text so every value can be checked before conversion."""
    path = Path(path)
    if not path.is_file():
        raise DataQualityError(
            f"File not found: {path}. Check the path, e.g. data/transactions_2026.csv.")
    try:
        # dtype=str keeps "abc" or "inf" visible for validation instead of
        # letting pandas guess a type; empty cells still become NaN.
        raw = pd.read_csv(path, sep=",", encoding="utf-8-sig", dtype=str)
    except pd.errors.EmptyDataError:
        raise DataQualityError(
            f"{path} is empty: expected a header row with {', '.join(FIELDNAMES)}.") from None
    except pd.errors.ParserError as error:
        raise DataQualityError(f"{path} is not a well-formed CSV: {error}") from None

    missing = [column for column in FIELDNAMES if column not in raw.columns]
    if missing:
        raise DataQualityError(
            f"Missing column(s): {', '.join(missing)}. "
            f"Expected exactly: {', '.join(FIELDNAMES)}.")
    if raw.empty:
        raise DataQualityError(f"{path} has a header but no transactions (empty dataset).")
    # Keep only the six contract columns, in a fixed order.
    return raw.loc[:, list(FIELDNAMES)]


def find_problems(raw: pd.DataFrame) -> pd.Series:
    """Return one text per row: '' if valid, otherwise every reason joined by '; '."""
    dates = pd.to_datetime(raw["date"], format="%Y-%m-%d", errors="coerce")
    amounts = pd.to_numeric(raw["amount"], errors="coerce")
    id_counts = raw["id"].map(raw["id"].value_counts())

    # Each check is a boolean mask: True means "this row breaks the rule".
    checks = {
        "id is missing": raw["id"].isna(),
        "id must look like T001": raw["id"].notna() & ~raw["id"].str.fullmatch(r"T\d{3,}", na=False),
        "duplicate id (all copies excluded)": raw["id"].notna() & (id_counts > 1),
        "date is missing": raw["date"].isna(),
        "date must be a real date in YYYY-MM-DD format": raw["date"].notna() & (
            dates.isna() | ~raw["date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}", na=False)),
        "kind must be income or expense": ~raw["kind"].isin(KINDS),
        f"category must be one of {', '.join(sorted(CATEGORIES))}": ~raw["category"].isin(CATEGORIES),
        "amount is missing": raw["amount"].isna(),
        "amount is not a number": raw["amount"].notna() & amounts.isna(),
        "amount has spaces around the number": raw["amount"].notna() & (raw["amount"] != raw["amount"].str.strip()),
        "amount must be greater than 0 and finite": amounts.notna() & ~(
            np.isfinite(amounts) & (amounts > 0)),
        f"currency must be one of {', '.join(sorted(CURRENCIES))}": ~raw["currency"].isin(CURRENCIES),
    }

    reasons = pd.Series("", index=raw.index)
    for message, broken in checks.items():
        reasons = reasons.where(~broken, reasons + message + "; ")
    return reasons.str.rstrip("; ")


def split_valid_invalid(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (valid, invalid). Valid rows get real dtypes; invalid rows keep
    their original text plus the CSV line number and the reason."""
    reasons = find_problems(raw)
    is_invalid = reasons != ""

    invalid = raw.loc[is_invalid].copy()
    invalid.insert(0, "line", invalid.index + 2)  # +1 header, +1 because index starts at 0
    invalid["reason"] = reasons[is_invalid]

    valid = raw.loc[~is_invalid].copy()
    valid["date"] = pd.to_datetime(valid["date"], format="%Y-%m-%d")
    valid["amount"] = pd.to_numeric(valid["amount"])
    return valid.reset_index(drop=True), invalid.reset_index(drop=True)


def load_transactions_frame(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Convenience: load_raw + split_valid_invalid."""
    return split_valid_invalid(load_raw(path))
