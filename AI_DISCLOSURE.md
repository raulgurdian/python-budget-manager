# AI disclosure

I used AI tools as a tutor and reviewer while building this project.

**OpenAI ChatGPT** walked me through the coding process step by step during an interactive Python tutoring session. It explained the concepts, suggested the layered structure (CLI / service / storage / validation), and set up the exercises as outlines: function definitions, docstrings, and the prints and prompts around them. I wrote the code that fills in those parts, including the function bodies that do the validation, calculations, and file handling. When I made mistakes, it pointed out the errors and explained how to correct them. It also helped me prepare the tests, the sample data, and the documentation.

**Anthropic Claude** checked and reviewed my original code on GitHub against the assignment slides. Following that review, it made a few small fixes: Python 3.9 compatibility (`from __future__ import annotations`), a confirmation before saving an empty list over an existing file, and a clearer "file not found" message.

**What I did myself:** I wrote the function bodies, chose the data rules (allowed categories, EUR/USD only, IDs like `T001`), ran the program and the tests, and checked that invalid input is rejected with clear messages. I understand each module and can explain how it works.

**Why I used AI:** to learn how a small Python project is split into testable layers, with guidance at each step, while still writing and understanding the code myself.

## Release 2 (Practice 2 — pandas)

### 1. Tools and what they did
- **OpenAI ChatGPT:** Used as in Practice 1, to understand the pandas concepts
  behind the assignment. I wrote my own practice versions of the functions there.
- **Anthropic Claude (Claude Code):** Helped write the submitted Release 2 code
  (`data_quality.py`, `analysis.py`, `export.py`, `analysis_cli.py` and the new
  `__main__.py`), the tests in `tests/test_analysis.py`, the sample files
  `data/transactions_2026.csv` and `data/invalid_cases.csv`, the example exports in
  `exports/`, and first drafts of the Release 2 sections of `README.md` and
  `DESIGN.md`, following the methods from the course slides (Sessions 14–17).

### 2. Why I used them and what I did myself
I followed the same learning process as Practice 1: first understanding the
concepts and practicing with ChatGPT, then working through the code with Claude.

- I asked for the project to be built in small local commits without pushing, so I
  could review each step before anything was submitted.
- I compared the submitted code with my own practice versions
  from ChatGPT. 
- I reviewed every new file line by line, making sure I understood the reasoning
  and the pandas theory behind each step, and ran experiments in the Python console
  (for example boolean masks, `transform("sum")` versus `sum()`, and
  `to_period("M")` versus `.dt.month`), predicting results before running them.
- I ran the program and the full test suite on my own laptop (macOS, Python 3.9.6,
  pandas 2.3.3).
- While checking totals I found that Claude had miscounted the EUR expense rows
  (it said 17; the file has 16).
- I found that an amount with a space (`" 25"`) was silently accepted, decided to fix
  it rather than only document it, and added the test and the rule (lines suggested
  by Claude) myself, running them to confirm the failure and then the fix.

### 3. Two AI outputs I checked
**Check 1 — overview totals.**
Input: `python -m budget_manager analyze data/transactions_2026.csv`.
Expected: EUR expenses 2920.80, from summing the 16 EUR expense rows of
`data/transactions_2026.csv` myself in Numbers.
Actual: 2920.80 (EUR income 6100.00, balance 3179.20).
Correction: none needed for the code. Claude's statement that there were 17 such
rows was wrong; there are 16.

**Check 2 — amount with a leading space.**
Input: a row with amount `" 25"`.
Expected: reported as invalid, since the README says values are checked exactly
as written.
Actual: accepted as a valid amount of 25, because `pd.to_numeric` ignores
surrounding spaces.
Correction: I wrote a test (`test_amount_with_spaces_is_reported`) and ran it to see
it fail, then added a rule in `find_problems` that reports amounts with spaces around
them. Claude pointed out that without a `notna()` guard an empty amount would also
be reported as having spaces, so the rule only checks amounts that are present.
After the change all 32 tests pass, and `" 25"` is now reported as
"amount has spaces around the number".

### 4. How it works
- **Monthly grouping:** Groups transactions by extracting the month and year from
  their dates. They are also grouped by currency, and for each group it calculates
  income, expenses and balance.
- **Category percentage:** Groups expenses by category and calculates their
  percentage weight relative to total expenses in the same currency. If a currency
  has no expenses, the percentage shows N/A instead of dividing by zero.
- **Invalid-row handling:** Validates each transaction and displays an error message
  identifying the incorrect row and the reason for rejection. Invalid rows are left
  out of all calculations, both copies of a duplicate ID are excluded, and the
  original file is never changed.
  