# AI disclosure

I used AI tools as a tutor and reviewer while building this project.

**OpenAI ChatGPT** walked me through the coding process step by step during an interactive Python tutoring session. It explained the concepts, suggested the layered structure (CLI / service / storage / validation), and set up the exercises as outlines: function definitions, docstrings, and the prints and prompts around them. I wrote the code that fills in those parts, including the function bodies that do the validation, calculations, and file handling. When I made mistakes, it pointed out the errors and explained how to correct them. It also helped me prepare the tests, the sample data, and the documentation.

**Anthropic Claude** checked and reviewed my original code on GitHub against the assignment slides. Following that review, it made a few small fixes: Python 3.9 compatibility (`from __future__ import annotations`), a confirmation before saving an empty list over an existing file, and a clearer "file not found" message.

**What I did myself:** I wrote the function bodies, chose the data rules (allowed categories, EUR/USD only, IDs like `T001`), ran the program and the tests, and checked that invalid input is rejected with clear messages. I understand each module and can explain how it works.

**Why I used AI:** to learn how a small Python project is split into testable layers, with guidance at each step, while still writing and understanding the code myself.

## Release 2 (Practice 2 — pandas)

**Tool:** Anthropic Claude (Claude Code).

**What it generated:** the Release 2 code (`data_quality.py`, `analysis.py`, `export.py`, `analysis_cli.py`, the new `__main__.py` dispatch), the tests in `tests/test_analysis.py`, the sample files `data/transactions_2026.csv` and `data/invalid_cases.csv`, the example exports in `exports/`, and first drafts of the Release 2 sections of `README.md` and `DESIGN.md`. It worked step by step in separate local commits so I could read each part, following the methods from the course slides (Sessions 14–17).

**Why I used it and what I did myself:**
<!-- TODO (write in your own words): why you used AI, what you decided or changed, what you ran and read. -->

### Two AI outputs I checked

<!-- TODO: fill in with checks YOU ran yourself. Suggestions below; replace with your own results. -->

1. **Input:** … **Expected:** … **Actual:** … **Correction:** …
   <!-- Suggestion: run `python -m budget_manager analyze data/transactions_2026.csv`, then add the EUR expense rows yourself (calculator or a spreadsheet). Expected 2920.80; compare with the overview. -->
2. **Input:** … **Expected:** … **Actual:** … **Correction:** …
   <!-- Suggestion: in analysis.py, remove `.where(denominator > 0)` and run the tests. Expected: a test fails. Actual: all pass, because pandas returns NaN for 0.0/0.0 instead of raising ZeroDivisionError. The guard was kept for clarity and the code comment was corrected to say this. -->

### How it works (my own words)

<!-- TODO: required by the assignment for AI-assisted work. Write each in 2–4 sentences, in your own words. -->

- **Monthly grouping:** …
- **Category percentage:** …
- **Invalid-row handling:** …
