"""Write report DataFrames to CSV without ever touching the input file."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pandas as pd

MONTHLY_FILE = "monthly_summary.csv"
RANKING_FILE = "category_ranking.csv"
INVALID_FILE = "invalid_rows.csv"


def write_csv_safely(table: pd.DataFrame, target: str | Path,
                     protected: str | Path | None = None) -> Path:
    """Write via a temporary file, then rename, so a crash never leaves a
    half-written report. Refuse to overwrite the `protected` (input) file."""
    target = Path(target)
    if protected is not None and target.resolve() == Path(protected).resolve():
        raise ValueError(f"Refusing to overwrite the original transaction file: {target}.")
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", newline="", encoding="utf-8") as file:
            table.to_csv(file, index=False, na_rep="N/A")
        os.replace(temp_name, target)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise
    return target


def export_reports(monthly: pd.DataFrame, ranking: pd.DataFrame, invalid: pd.DataFrame,
                   out_dir: str | Path, source: str | Path) -> list[Path]:
    """Export the monthly summary, category ranking and (if any) invalid rows."""
    out_dir = Path(out_dir)
    written = [write_csv_safely(monthly, out_dir / MONTHLY_FILE, source),
               write_csv_safely(ranking, out_dir / RANKING_FILE, source)]
    if not invalid.empty:
        written.append(write_csv_safely(invalid, out_dir / INVALID_FILE, source))
    return written
