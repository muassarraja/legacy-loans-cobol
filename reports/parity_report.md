# COBOL-to-Python Loan Payment Calculator Parity Report

## Executive Summary

- **COBOL reference compiler**: `cobc (GnuCOBOL) 3.2.0` compiling unmodified `programs/LOANRATE.CBL` (`cobc -x -I copybooks`).
- **Total agreed test cases**: 30 (5 repository loans + 25 rounding, zero/min, high-rate/overflow, and signed/large-principal boundary cases).
- **COBOL-parity mode (`PaymentMode.COBOL_EXACT`)**: **30/30 exact matches** (0 mismatches) across both the Python library and the batch CLI, including line-for-line `LOANRATE` stdout parity.
- **Standard financial rounding mode (`PaymentMode.STANDARD`, `ROUND_HALF_UP`)**: differs from COBOL on **19/30** cases, exposing where legacy COBOL fixed-point truncation, `WS-RATE-FACTOR` wraparound, or `ON SIZE ERROR` handling diverges from standard half-up amortization.

## Key Findings

1. **Every arithmetic step in `LOANRATE.CBL` truncates toward zero (no `ROUNDED` clause)**:
   - `WS-MONTHLY-RATE` (`PIC 9(3)V9(8)`), `WS-RATE-FACTOR` (`PIC 9(5)V9(8)`), `WS-NUMERATOR` (`PIC S9(13)V9(8)`), `WS-DENOMINATOR` (`PIC S9(13)V9(8)`), and `MONTHLY-PAYMENT` (`PIC S9(9)V99`) all truncate fractional digits rather than rounding. On `$250,000.00` at `6.50%` for `360` months, COBOL outputs `$1,580.16` vs standard `$1,580.17`.
2. **Silent high-order overflow on `WS-RATE-FACTOR`**:
   - `COMPUTE WS-RATE-FACTOR = (1 + WS-MONTHLY-RATE) ** LOAN-TERM-MONTHS` has no `ON SIZE ERROR` guard. When `(1 + r)^n >= 100,000` (for example `30.00%` over `467` months, where `1.025^467 = 101,731.09...`), COBOL silently wraps modulo `100,000` to `1,731.09...`, shifting the monthly payment from `$250.00` to `$250.13`.
3. **`ON SIZE ERROR` behavior on zero rate, zero term, and payment overflow**:
   - `0.00%` interest or `0` months produces `WS-DENOMINATOR = 0`, which triggers `ERROR: SIZE ERROR IN PAYMENT CALC`. Monthly payments >= `$1,000,000,000.00` exceed `PIC S9(9)V99` and also trigger `SIZE ERROR IN PAYMENT CALC`.
4. **Negative principal display formatting**:
   - `MONTHLY-PAYMENT` is signed (`PIC S9(9)V99`), so a negative principal yields a negative internal payment (`-860.66`), but `WS-DISPLAY-PAYMENT` (`PIC $$$,$$$,$$9.99`) omits a sign character and prints the unsigned magnitude (`$860.66`).
5. **Repository build and sample data defects (observed without modifying COBOL files)**:
   - `Makefile` passes `-free` and omits `-I copybooks`, which fails to compile because the COBOL sources use fixed-format column-7 comments.
   - `data/LOAN-MASTER.dat` is misaligned with `copybooks/LOAN.CPY` (`LOAN-ACCOUNT-NUMBER` has 12 digits instead of 10, and signed fields include an explicit leading `+`). Running unmodified `LOANRATE` directly on `data/LOAN-MASTER.dat` produces:

```text
LOAN 000000000001 PRINCIPAL=+RT+00000250.00 RATE=000.06 TERM=5003 PAYMENT= $5,670,748.97
LOAN 000000000002 PRINCIPAL=+TO+00000150.00 RATE=000.08 TERM=9000 PAYMENT= $8,289,198.59
LOAN 000000000003 ERROR: SIZE ERROR IN PAYMENT CALC
```

## Full Comparison Table (30 Agreed Test Cases)

| Case ID | Category | Principal | Rate (%) | Term | COBOL Reference | Python (`cobol`) | Match | Python (`standard`) | Std - COBOL |
|---|---|---:|---:|---:|---:|---:|:---:|---:|---:|
| `repo_master_01_mortgage_250k` | repo_samples | 250000.00 | 6.50 | 360 | $1,580.16 | $1,580.16 | MATCH | $1,580.17 | +0.01 |
| `repo_master_02_auto_150k` | repo_samples | 150000.00 | 8.90 | 60 | $3,106.47 | $3,106.47 | MATCH | $3,106.48 | +0.01 |
| `repo_master_03_personal_50k` | repo_samples | 50000.00 | 12.00 | 36 | $1,660.71 | $1,660.71 | MATCH | $1,660.72 | +0.01 |
| `repo_input_04_mortgage_300k` | repo_samples | 300000.00 | 5.50 | 360 | $1,703.36 | $1,703.36 | MATCH | $1,703.37 | +0.01 |
| `repo_input_05_personal_80k` | repo_samples | 80000.00 | 15.00 | 24 | $3,878.93 | $3,878.93 | MATCH | $3,878.93 | 0.00 |
| `rounding_exact_half_cent_1m` | rounding | 10001.00 | 6.00 | 1 | $10,051.00 | $10,051.00 | MATCH | $10,051.01 | +0.01 |
| `rounding_below_half_cent_1m` | rounding | 10000.50 | 6.00 | 1 | $10,050.50 | $10,050.50 | MATCH | $10,050.50 | 0.00 |
| `rounding_near_penny_truncation` | rounding | 10001.98 | 6.00 | 1 | $10,051.98 | $10,051.98 | MATCH | $10,051.99 | +0.01 |
| `rounding_near_dollar_truncation` | rounding | 9999.99 | 12.00 | 1 | $10,099.98 | $10,099.98 | MATCH | $10,099.99 | +0.01 |
| `rounding_exact_monthly_rate_12pct_12m` | rounding | 10000.00 | 12.00 | 12 | $888.48 | $888.48 | MATCH | $888.49 | +0.01 |
| `rounding_repeating_rate_7pct_360m` | rounding | 200000.00 | 7.00 | 360 | $1,330.60 | $1,330.60 | MATCH | $1,330.60 | 0.00 |
| `rounding_repeating_rate_11pct_120m` | rounding | 75000.00 | 11.00 | 120 | $1,033.12 | $1,033.12 | MATCH | $1,033.13 | +0.01 |
| `rounding_fractional_principal_cents` | rounding | 12345.67 | 4.75 | 48 | $282.91 | $282.91 | MATCH | $282.92 | +0.01 |
| `boundary_zero_interest_rate` | zero_and_min | 10000.00 | 0.00 | 12 | ERROR: SIZE ERROR IN PAYMENT CALC | ERROR: SIZE ERROR IN PAYMENT CALC | MATCH | $833.33 | mode diff |
| `boundary_zero_term_months` | zero_and_min | 10000.00 | 5.00 | 0 | ERROR: SIZE ERROR IN PAYMENT CALC | ERROR: SIZE ERROR IN PAYMENT CALC | MATCH | ERROR: TERM MUST BE POSITIVE | mode diff |
| `boundary_zero_rate_and_zero_term` | zero_and_min | 10000.00 | 0.00 | 0 | ERROR: SIZE ERROR IN PAYMENT CALC | ERROR: SIZE ERROR IN PAYMENT CALC | MATCH | ERROR: TERM MUST BE POSITIVE | mode diff |
| `boundary_zero_principal` | zero_and_min | 0.00 | 5.00 | 12 | $0.00 | $0.00 | MATCH | $0.00 | 0.00 |
| `boundary_one_cent_principal` | zero_and_min | 0.01 | 6.00 | 12 | $0.00 | $0.00 | MATCH | $0.00 | 0.00 |
| `boundary_one_month_term_12pct` | zero_and_min | 10000.00 | 12.00 | 1 | $10,100.00 | $10,100.00 | MATCH | $10,100.00 | 0.00 |
| `boundary_min_rate_001pct_1m` | zero_and_min | 100000.00 | 0.01 | 1 | $100,000.83 | $100,000.83 | MATCH | $100,000.83 | 0.00 |
| `boundary_min_rate_001pct_360m` | zero_and_min | 100000.00 | 0.01 | 360 | $278.19 | $278.19 | MATCH | $278.20 | +0.01 |
| `boundary_high_rate_24pct_60m` | high_and_overflow | 50000.00 | 24.00 | 60 | $1,438.39 | $1,438.39 | MATCH | $1,438.40 | +0.01 |
| `boundary_very_high_rate_9999pct_12m` | high_and_overflow | 10000.00 | 99.99 | 12 | $1,349.89 | $1,349.89 | MATCH | $1,349.90 | +0.01 |
| `boundary_long_term_600m_6pct` | high_and_overflow | 500000.00 | 6.00 | 600 | $2,632.02 | $2,632.02 | MATCH | $2,632.02 | 0.00 |
| `boundary_max_term_9999m_low_rate` | high_and_overflow | 100000.00 | 0.12 | 9999 | $15.82 | $15.82 | MATCH | $15.82 | 0.00 |
| `boundary_rate_factor_just_below_wrap` | high_and_overflow | 10000.00 | 30.00 | 466 | $250.00 | $250.00 | MATCH | $250.00 | 0.00 |
| `boundary_rate_factor_wrap_467m` | high_and_overflow | 10000.00 | 30.00 | 467 | $250.13 | $250.13 | MATCH | $250.00 | -0.13 |
| `boundary_large_principal_near_max_payment` | large_and_sign | 999999999.00 | 12.00 | 12 | $88,848,788.67 | $88,848,788.67 | MATCH | $88,848,788.59 | -0.08 |
| `boundary_payment_size_error_overflow` | large_and_sign | 99999999999.00 | 12.00 | 12 | ERROR: SIZE ERROR IN PAYMENT CALC | ERROR: SIZE ERROR IN PAYMENT CALC | MATCH | $8,884,878,867.75 | mode diff |
| `boundary_negative_principal` | large_and_sign | -10000.00 | 6.00 | 12 | $860.66 | $860.66 | MATCH | $-860.66 | 0.00 |

## Unverified and Out-of-Scope Items

- **IBM Enterprise COBOL / z/OS mainframe execution**: Reference outputs were captured with `GnuCOBOL 3.2.0` on Linux x86_64. Intermediate precision of exponentiation `(1 + r) ** n` and `PIC` truncation on IBM Enterprise COBOL (`ARITH(COMPAT)` vs `ARITH(EXTEND)`) was not tested on z/OS hardware.
- **EBCDIC signed overpunch encoding**: The Python fixed-width codec implements GnuCOBOL ASCII trailing overpunch (`p`..`y` for negative `0`..`9`). Mainframe EBCDIC zoned decimal overpunch (`}` and `J`..`R`) is not verified here.
- **Other COBOL programs in this repository**: `programs/LOANPROC.CBL` (credit-score validation batch job) and `programs/LOANPYMT.CBL` (amortization schedule generator, which uses `ROUNDED` on per-period interest) were compiled cleanly with `cobc -x -I copybooks`, but only the loan payment calculator (`LOANRATE.CBL`) was ported and parity-tested.
- **Cross-repository Java/Kafka/SQL consumers**: Byte-level compatibility with `banking-java-gateway` (`LoanCobolAdapter.java`), `banking-kafka-schemas`, `banking-notifications-service`, and `banking-infrastructure` was not verified because those repositories are external to this repo.
- **Unmodified `Makefile` and `data/LOAN-MASTER.dat`**: Left untouched to preserve the original legacy repository files; both defects are documented above for upstream remediation.
