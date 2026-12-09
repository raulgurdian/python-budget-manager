"""Release 2 (pandas) tests. Expected numbers were calculated by hand /
with a plain-Python loop over data/transactions_2026.csv, not with pandas."""
import contextlib
import hashlib
import io
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from budget_manager.analysis import (category_ranking, filter_transactions,
                                     monthly_summary, overview)
from budget_manager.analysis_cli import run
from budget_manager.data_quality import (DataQualityError, load_raw,
                                         load_transactions_frame, split_valid_invalid)
from budget_manager.export import RANKING_FILE, MONTHLY_FILE, export_reports, write_csv_safely

DATA = Path(__file__).resolve().parent.parent / "data"
SAMPLE = DATA / "transactions_2026.csv"
INVALID = DATA / "invalid_cases.csv"
HEADER = "id,date,kind,category,amount,currency\n"


def write_temp_csv(folder: str, text: str) -> Path:
    path = Path(folder) / "input.csv"
    path.write_text(text, encoding="utf-8")
    return path


class NormalSummaryTests(unittest.TestCase):
    def setUp(self):
        self.valid, self.invalid = load_transactions_frame(SAMPLE)

    def test_sample_is_fully_valid(self):
        self.assertEqual(len(self.valid), 24)
        self.assertTrue(self.invalid.empty)

    def test_overview_keeps_currencies_separate(self):
        table = overview(self.valid).set_index("currency")
        self.assertEqual(table.loc["EUR"].to_dict(),
                         {"transactions": 19, "income": 6100.0, "expenses": 2920.8, "balance": 3179.2})
        self.assertEqual(table.loc["USD"].to_dict(),
                         {"transactions": 5, "income": 650.0, "expenses": 52.5, "balance": 597.5})

    def test_monthly_summary_per_currency_and_year_month(self):
        table = monthly_summary(self.valid)
        self.assertEqual(list(zip(table["currency"], table["month"])),
                         [("EUR", "2026-09"), ("EUR", "2026-10"), ("EUR", "2026-11"),
                          ("USD", "2026-09"), ("USD", "2026-10"), ("USD", "2026-11")])
        self.assertEqual(list(table["expenses"]), [920.4, 1061.5, 938.9, 30.0, 22.5, 0.0])
        self.assertEqual(list(table["balance"]), [1079.6, 938.5, 1161.1, 120.0, 177.5, 300.0])

    def test_category_ranking_sorted_with_shares(self):
        eur = category_ranking(self.valid).query("currency == 'EUR'")
        self.assertEqual(list(eur["category"]),
                         ["housing", "food", "other", "transport", "entertainment"])
        self.assertEqual(list(eur["total_expense"]), [2250.0, 357.4, 120.0, 105.0, 88.4])
        self.assertEqual(eur["share_pct"].iloc[0], 77.03)     # 2250 / 2920.8
        self.assertTrue((eur["currency_total_expense"] == 2920.8).all())
        self.assertAlmostEqual(eur["share_pct"].sum(), 100.0, places=1)


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.valid, _ = load_transactions_frame(SAMPLE)

    def test_filter_by_month_and_category(self):
        rows = filter_transactions(self.valid, month="2026-10", category="food")
        self.assertEqual(list(rows["id"]), ["T011", "T014", "T017"])
        self.assertEqual(overview(rows).set_index("currency").loc["EUR", "expenses"], 111.0)

    def test_filter_does_not_change_the_input(self):
        before = self.valid.copy()
        filter_transactions(self.valid, month="2026-09")
        pd.testing.assert_frame_equal(self.valid, before)

    def test_invalid_filter_values_are_rejected(self):
        for kwargs in ({"month": "2026-13"}, {"month": "10/2026"}, {"category": "travel"}):
            with self.subTest(**kwargs), self.assertRaises(ValueError):
                filter_transactions(self.valid, **kwargs)


class BoundaryTests(unittest.TestCase):
    def test_zero_total_expenses_gives_na_not_division_by_zero(self):
        valid, _ = load_transactions_frame(SAMPLE)
        november = filter_transactions(valid, month="2026-11")
        usd = category_ranking(november).query("currency == 'USD'")
        self.assertEqual(list(usd["category"]), ["(no expenses)"])
        self.assertEqual(usd["total_expense"].iloc[0], 0.0)
        self.assertTrue(pd.isna(usd["share_pct"].iloc[0]))

    def test_smallest_positive_amount_accepted_zero_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write_temp_csv(folder, HEADER + "T001,2026-01-31,expense,food,0.01,EUR\n"
                                           "T002,2026-01-31,expense,food,0,EUR\n")
            valid, invalid = load_transactions_frame(path)
        self.assertEqual(list(valid["id"]), ["T001"])
        self.assertEqual(list(invalid["id"]), ["T002"])

    def test_same_month_number_in_different_years_stays_separate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write_temp_csv(folder, HEADER + "T001,2025-01-10,expense,food,10,EUR\n"
                                           "T002,2026-01-10,expense,food,20,EUR\n")
            valid, _ = load_transactions_frame(path)
        self.assertEqual(list(monthly_summary(valid)["month"]), ["2025-01", "2026-01"])


class InvalidDataTests(unittest.TestCase):
    def test_each_invalid_row_has_the_right_reason(self):
        valid, invalid = load_transactions_frame(INVALID)
        self.assertEqual(list(valid["id"]), ["T101", "T102"])
        reasons = dict(zip(invalid["line"], invalid["reason"]))
        self.assertEqual(len(reasons), 13)
        self.assertIn("duplicate id", reasons[4])
        self.assertIn("duplicate id", reasons[5])          # BOTH copies of T103
        self.assertIn("date must be a real date", reasons[6])   # 2026-02-30
        self.assertEqual(reasons[7], "amount is not a number")  # abc
        self.assertIn("greater than 0", reasons[8])         # -5
        self.assertIn("greater than 0", reasons[16])        # inf
        self.assertEqual(reasons[12], "date is missing")

    def test_one_row_can_break_several_rules(self):
        raw = pd.DataFrame([{"id": "X", "date": "2026-1-5", "kind": "expense",
                             "category": "food", "amount": "-1", "currency": "GBP"}])
        _, invalid = split_valid_invalid(raw)
        self.assertEqual(invalid["reason"].iloc[0].count(";"), 3)  # id, date, amount, currency

    def test_amount_with_spaces_is_reported(self):
        raw = pd.DataFrame([{"id": "T001", "date": "2026-01-01", "kind": "expense",
                             "category": "food", "amount": " 25", "currency": "EUR"}])
        valid, invalid = split_valid_invalid(raw)
        self.assertTrue(valid.empty)
        self.assertEqual(invalid["reason"].iloc[0], "amount has spaces around the number")

    def test_original_file_is_never_modified(self):
        before = hashlib.sha256(INVALID.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            run(["export", str(INVALID), "--out-dir", folder])
        self.assertEqual(hashlib.sha256(INVALID.read_bytes()).hexdigest(), before)

    def test_missing_file_missing_columns_and_empty_dataset(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(DataQualityError, "File not found"):
                load_raw(Path(folder) / "missing.csv")
            with self.assertRaisesRegex(DataQualityError, "Missing column.*kind, amount"):
                load_raw(write_temp_csv(folder, "id,date,category,currency\n"))
            with self.assertRaisesRegex(DataQualityError, "empty dataset"):
                load_raw(write_temp_csv(folder, HEADER))
            with self.assertRaisesRegex(DataQualityError, "is empty"):
                load_raw(write_temp_csv(folder, ""))


class ExportTests(unittest.TestCase):
    def test_export_and_read_back(self):
        valid, invalid = load_transactions_frame(SAMPLE)
        monthly, ranking = monthly_summary(valid), category_ranking(valid)
        with tempfile.TemporaryDirectory() as folder:
            export_reports(monthly, ranking, invalid, folder, SAMPLE)
            monthly_back = pd.read_csv(Path(folder) / MONTHLY_FILE, dtype={"month": str})
            ranking_back = pd.read_csv(Path(folder) / RANKING_FILE)
        self.assertEqual(list(monthly_back.columns),
                         ["currency", "month", "transactions", "income", "expenses", "balance"])
        pd.testing.assert_frame_equal(monthly_back, monthly, check_dtype=False)
        pd.testing.assert_frame_equal(ranking_back, ranking, check_dtype=False)

    def test_na_share_is_written_as_text_na(self):
        valid, _ = load_transactions_frame(SAMPLE)
        ranking = category_ranking(filter_transactions(valid, month="2026-11"))
        with tempfile.TemporaryDirectory() as folder:
            path = write_csv_safely(ranking, Path(folder) / "ranking.csv")
            last_line = path.read_text(encoding="utf-8").strip().splitlines()[-1]
        self.assertEqual(last_line, "USD,(no expenses),1,0.0,0.0,N/A")

    def test_refuses_to_overwrite_the_input_file(self):
        with tempfile.TemporaryDirectory() as folder:
            source = write_temp_csv(folder, HEADER + "T001,2026-01-31,expense,food,5,EUR\n")
            with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
                write_csv_safely(pd.DataFrame({"a": [1]}), source, protected=source)
            self.assertIn("T001", source.read_text(encoding="utf-8"))


class CommandLineTests(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = run(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_analyze_command_prints_reports(self):
        code, out, _ = self.run_cli("analyze", str(SAMPLE), "--category", "housing")
        self.assertEqual(code, 0)
        self.assertIn("-> 3 transaction(s)", out)
        self.assertIn("2250.00", out)

    def test_missing_file_gives_clear_message_and_exit_code(self):
        code, _, err = self.run_cli("analyze", "no_such_file.csv")
        self.assertEqual(code, 1)
        self.assertIn("File not found: no_such_file.csv", err)

    def test_check_command_lists_invalid_lines(self):
        code, out, _ = self.run_cli("check", str(INVALID))
        self.assertEqual(code, 2)
        self.assertIn("valid: 2 | invalid: 13", out)
        self.assertIn("line 7 (id T105): amount is not a number", out)


if __name__ == "__main__":
    unittest.main()
