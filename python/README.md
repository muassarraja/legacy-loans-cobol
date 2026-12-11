# Python Loan Payment Calculator

Maintainable Python modernization of `programs/LOANRATE.CBL` using `decimal.Decimal` arithmetic with no runtime third-party dependencies.

## Features

- **Library API (`loan_calculator`)**:
  - `calculate_monthly_payment(principal, annual_rate_pct, term_months, mode=PaymentMode.COBOL_EXACT)` reproduces `LOANRATE.CBL` paragraph `1000-CALCULATE-PAYMENT`, including fixed-point truncation of `WS-MONTHLY-RATE`, `WS-RATE-FACTOR`, `WS-NUMERATOR`, `WS-DENOMINATOR`, and `MONTHLY-PAYMENT`, silent left-truncation on `WS-RATE-FACTOR` overflow, and `ON SIZE ERROR` handling.
  - `calculate_standard_payment(...)` (or `mode=PaymentMode.STANDARD`) computes high-precision `Decimal` amortization with `ROUND_HALF_UP` to 2 decimal places and explicit `0%` interest handling.
  - `parse_loan_record`, `encode_loan_record`, and `format_cobol_output_line` handle `copybooks/LOAN.CPY` 94-byte fixed-width records and `LOANRATE` output formatting.
- **CLI (`python3 -m loan_calculator`)**:
  - Single calculation: `PYTHONPATH=python/src python3 -m loan_calculator --principal 250000.00 --rate 6.50 --term 360`
  - JSON output: add `--json`
  - Batch file mode: `PYTHONPATH=python/src python3 -m loan_calculator --file path/to/LOAN-MASTER.dat`

## Running Tests

```bash
cd python
pytest -v
```
