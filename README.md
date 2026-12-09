# Personal Budget Manager — Release 2 (pandas)

A Python command-line budget manager. **Release 1** (Practice 1) records income and expenses through an interactive menu. **Release 2** (Practice 2) adds a pandas analysis: it reads a transaction CSV, reports invalid rows, calculates per-currency summaries and exports reports to CSV.

> Reviewed version: commit `TODO-fill-in-after-final-commit` (run `git rev-parse --short HEAD`).

## Requirements and setup

- Python **3.9+** for the Release 1 menu; Release 2 also needs **pandas 2.0 or newer** (tested with pandas 2.2.3 and 3.0.5). On macOS/Linux the command may be `python3` instead of `python`.
- Clone or download this repository; open a terminal in the repository root.
- Install pandas: `python -m pip install -r requirements.txt`
- Set the source path so Python can find the package:

```bash
# macOS / Linux
export PYTHONPATH=src
# Windows PowerShell
$env:PYTHONPATH = "src"
```

## Release 2 — pandas analysis commands

All commands run from the repository root after setting `PYTHONPATH` (see above).

| Task | Command |
|---|---|
| Analyse a supplied file | `python -m budget_manager analyze data/transactions_2026.csv` |
| Filter by year-month | `python -m budget_manager analyze data/transactions_2026.csv --month 2026-10` |
| Filter by category | `python -m budget_manager analyze data/transactions_2026.csv --category food` |
| Filter by both | `python -m budget_manager analyze data/transactions_2026.csv --month 2026-10 --category food` |
| Export the reports | `python -m budget_manager export data/transactions_2026.csv --out-dir exports` |
| Export a filtered view | `python -m budget_manager export data/transactions_2026.csv --month 2026-11 --out-dir exports/2026-11` |
| Only check data quality | `python -m budget_manager check data/invalid_cases.csv` |

`python -m budget_manager` with **no command** still opens the Release 1 interactive menu.

**Exit codes:** `0` success · `1` the file cannot be analysed (missing file, missing columns, empty dataset, no valid rows, bad filter value) · `2` `check` found invalid rows.

### What `analyze` prints

1. **Data quality:** rows read, valid, invalid, and for each invalid row its CSV line number, id and reason.
2. **Overview** per currency: number of transactions, total income, total expenses, balance.
3. **Monthly summary** per currency and year-month (`2026-09`, …): transactions, income, expenses, balance.
4. **Expense ranking** per currency, highest first, with `share_pct` = category expenses ÷ **total expenses of the same currency in the same selection** × 100. If that total is 0, the share is shown as **N/A**.

With `--month` / `--category`, the matching transactions are listed first and every report uses only those rows. Different currencies are never added together.

### Example

```text
$ python -m budget_manager analyze data/transactions_2026.csv --month 2026-11
Rows read: 24 | valid: 24 | invalid: 0
Filter: month=2026-11, category=all -> 7 transaction(s)
...
== Overview (per currency) ==
currency  transactions  income  expenses  balance
     EUR             6 2100.00    938.90  1161.10
     USD             1  300.00      0.00   300.00
...
== Expense ranking and share (denominator: total expenses of that currency in the selection) ==
currency      category  rank  total_expense  currency_total_expense  share_pct
     EUR       housing     1         750.00                  938.90      79.88
     EUR          food     2         135.90                  938.90      14.47
     EUR     transport     3          35.00                  938.90       3.73
     EUR entertainment     4          18.00                  938.90       1.92
     USD (no expenses)     1           0.00                    0.00        N/A
```

```text
$ python -m budget_manager check data/invalid_cases.csv
Rows read: 15 | valid: 2 | invalid: 13
Invalid rows are excluded from every calculation (the file is not changed):
  line 4 (id T103): duplicate id (all copies excluded)
  line 5 (id T103): duplicate id (all copies excluded)
  line 6 (id T104): date must be a real date in YYYY-MM-DD format
  line 7 (id T105): amount is not a number
  ...
```

### Exported files

`export` writes to `--out-dir` (default `exports/`) and never to the input file (it refuses if the paths match):

- `monthly_summary.csv` — `currency, month, transactions, income, expenses, balance`
- `category_ranking.csv` — `currency, category, rank, total_expense, currency_total_expense, share_pct` (`N/A` when the denominator is 0)
- `invalid_rows.csv` — only if there are invalid rows: `line, id, date, kind, category, amount, currency, reason`

Each file is written to a temporary file first and then renamed, so an interrupted export never leaves a half-written report. Example outputs are committed in `exports/` (from `transactions_2026.csv`) and `exports/invalid_cases_example/` (from `invalid_cases.csv`).

### Data files

- `data/transactions_2026.csv` — 24 valid transactions, September–November 2026, income and expenses, 6 categories, EUR and USD.
- `data/invalid_cases.csv` — 2 valid rows and 13 invalid ones: duplicate ID (`T103` twice), impossible date (`2026-02-30`), wrong date format, missing date, non-numeric amount (`abc`), negative, zero and infinite amounts, unknown category, unsupported currency, unknown kind, malformed ID.
- Release 1 files (`sample_transactions.csv`, `invalid_*.csv`) are kept for the Release 1 tests.

### Validation rules (Release 2)

The same rules as Release 1 (`validation.py` constants are reused): ID `T` + at least 3 digits; date a real calendar date written `YYYY-MM-DD`; kind `income`/`expense`; category one of `entertainment, food, housing, other, salary, transport`; amount a number, finite and greater than 0; currency `EUR`/`USD`. Values are checked exactly as written: e.g. ` food` with a space or `2026-9-4` is reported, not silently corrected.

**Duplicate IDs:** if an ID appears more than once, **every** copy is reported as invalid and excluded, because the program cannot know which one is correct (see `DESIGN.md`).

## Interpretation of the sample data

*(Data: `data/transactions_2026.csv`, all 24 transactions; figures from `exports/`.)*

1. **Housing dominates spending.** Housing is 2,250.00 EUR of 2,920.80 EUR total EUR expenses, a **77.03 %** share; the next category, food, is only 12.24 % (357.40 EUR).
2. **About half of EUR income was kept.** EUR income was 6,100.00 and expenses 2,920.80, a balance of **3,179.20 EUR** (≈ 52 % of income). October had the highest EUR spending (1,061.50) because of a one-off 120.00 EUR "other" expense.
3. **Limitation:** the data is a small, made-up sample covering only three months, and EUR and USD cannot be combined into a single balance because the file has no exchange rates. The USD figures rest on just 5 transactions, so no trend can be drawn from them.

## Release 1 — interactive menu

```bash
python -m budget_manager
```

Options: **1** Add transaction, **2** List, **3** Report, **4** Save CSV, **5** Load CSV, **6** Exit.

### Example

Choose **1** and enter these values when prompted:

```text
Id: T001
Date: 2026-09-04
Kind: expense
Category: food
Amount: 18.50
Currency: EUR
```

Choose **3** to see a EUR balance of `-18.50` (when this is the only transaction); choose **4** to save `transactions.csv`. Restart and select **5** to load it, then **2** to list it. To explore the included sample data, copy `data/sample_transactions.csv` to `transactions.csv` before selecting **5**.

## Test

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

On Windows PowerShell after setting `PYTHONPATH`, use `python -m unittest discover -s tests -v`.

32 tests in total. `tests/test_analysis.py` (Release 2, 21 tests) checks a normal summary with exact expected totals (worked out by hand, without pandas), filters, boundary cases (zero expenses → N/A, smallest amount 0.01, same month in different years), invalid data (each bad row and its reason, the original file unchanged, missing file/columns, empty dataset), export + read-back, and the command-line interface. `tests/test_budget_manager.py` (Release 1) covers normal add/report behavior, negative and zero amounts, duplicate IDs, missing fields, invalid dates, unsupported values, non-finite numbers, separate currencies, CSV round-trip, invalid import with row numbers, every file in `data/` (valid and invalid), and a missing file.

## Data contract and input rules

Each transaction has exactly six fields: `id`, `date`, `kind`, `category`, `amount`, `currency`.

- `id`: unique, `T` followed by at least 3 digits (e.g., `T001`).
- `date`: actual calendar date formatted exactly `YYYY-MM-DD`.
- `kind`: `expense` or `income`.
- `category`: one of `entertainment`, `food`, `housing`, `other`, `salary`, `transport`.
- `amount`: positive, finite number converted to `float`.
- `currency`: `EUR` or `USD` (documented project restriction).
- Transactions with missing or extra fields are rejected; CSV imports are validated row by row and report the failing row.

## Acceptance criteria

Each rule below is checked by the tests or by a sample file in `data/`.

| Input | Expected result |
|---|---|
| `T001, 2026-09-04, expense, food, 18.50, EUR` | Accepted; report shows EUR balance `-18.50` |
| Amount `-10` | Rejected: `amount must be greater than zero and finite.` |
| Amount `0` | Rejected: `amount must be greater than zero and finite.` |
| Amount `oops`, `nan` or `inf` | Rejected: amount must be a positive, finite number |
| Date `2026-02-30` or `10/09/2026` | Rejected: `date must be a valid date in YYYY-MM-DD format.` |
| Category `holidays` | Rejected: `category must be one of: entertainment, food, housing, other, salary, transport.` |
| Kind `refund` or `Expense` | Rejected: `kind must be income or expense.` (no silent case correction) |
| Currency `GBP` | Rejected: `currency must be one of: EUR, USD.` |
| ID `T001` added twice | Rejected: `Duplicate transaction ID: T001.`; list stays unchanged |
| EUR and USD transactions | Reported separately; never added together |
| CSV with a bad row 3 | Whole file rejected with `Row 3: ...`; current data is not replaced |
| Save then load | Same transactions come back, amounts as numbers |

### Sample data

- `data/sample_transactions.csv`: five valid transactions in EUR and USD.
- Invalid files, one broken rule each (copy one to `transactions.csv` and choose **5** to see the error):

| File | Expected error |
|---|---|
| `invalid_transactions.csv` | `Row 2: amount must be greater than zero and finite.` |
| `invalid_zero_amount.csv` | `Row 3: amount must be greater than zero and finite.` |
| `invalid_date.csv` | `Row 3: date must be a valid date in YYYY-MM-DD format.` |
| `invalid_category.csv` | `Row 3: category must be one of: ...` |
| `invalid_currency.csv` | `Row 3: currency must be one of: EUR, USD.` |
| `invalid_duplicate_id.csv` | `Row 3: Duplicate transaction ID: T001.` |
| `invalid_header.csv` | `Row 1: CSV headers must be: id, date, kind, category, amount, currency.` |

## Modules

- `models.py`: record shape and field order.
- `validation.py`: consistent boundary validation.
- `services.py`: add, filter, and summarize records without I/O.
- `storage.py`: CSV save/load and import validation.
- `cli.py`: prompts, output and user-facing errors.
- `data_quality.py` (R2): loads the CSV with pandas, checks the six columns, flags invalid rows with reasons.
- `analysis.py` (R2): filter, overview, monthly summary and category ranking with pandas (no printing).
- `export.py` (R2): safe CSV export (temporary file + rename, never over the input file).
- `analysis_cli.py` (R2): the `analyze`, `export` and `check` commands and their messages.

## Known limitations

- The CLI saves/loads a default `transactions.csv` in the working directory; unsaved changes are lost upon exit.
- CSV save overwrites the destination file; always load before replacing stored data. Saving an empty list over an existing file asks for confirmation first.
- Only EUR and USD are accepted; totals are separated by currency, with no exchange rate conversion.
- Monetary totals use floating-point arithmetic, sufficient for this introductory exercise but not ideal for financial accounting; a future release should use `Decimal`.
- No undo, editing, budget limits, authentication, or multi-user support (outside Release 1).
- Release 1's menu save still writes the file directly (Release 2 exports use a temporary file + rename).
- Release 2: amounts are floats, rounded to 2 decimals for display and export; `Decimal` would be more exact.
- Release 2: the category list and currencies are fixed in code; a new category requires a code change.
- Release 2: only one month and/or one category can be selected per command (no date ranges).
- Release 2: a row with more fields than the header makes the whole file unreadable (reported as a malformed CSV) instead of flagging just that row.

## Reflection (exit ticket)

**What did I verify?** I verified that a CSV with an invalid row is rejected with its exact row number: `test_import_reports_row_number` writes a file whose second transaction has amount `-4`, and the test confirms the error is `Row 3: amount must be greater than zero and finite.` I also confirmed that adding a duplicate ID raises an error and leaves the transaction list unchanged.

**Which boundary changed my design?** Mixing currencies. My first idea was a single balance, but adding EUR and USD together without an exchange rate gives a meaningless number, so the report keeps separate totals for each currency.

**What would I refactor next?** In Release 2 I would change amounts from `float` to `Decimal` in `validation.py` and `services.py`, because floating-point arithmetic can cause small rounding errors in money totals.

## Submission evidence

See `DESIGN.md` for architecture rationale, `AI_DISCLOSURE.md` for assistance disclosure, `data/sample_transactions.csv` for valid sample records, and the `data/invalid_*.csv` files for deliberate failing examples (one per validation rule).
