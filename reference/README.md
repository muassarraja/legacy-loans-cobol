# COBOL Baseline Reference Capture

This directory holds the agreed test matrix and captured reference outputs from running the unmodified `programs/LOANRATE.CBL` program with GnuCOBOL 3.2.0.

## Compiling and Running the Original COBOL Program

The repository `Makefile` invokes `cobc -x -free programs/LOANRATE.CBL -o bin/LOANRATE`, which fails to compile because:
1. `programs/LOANRATE.CBL` and `copybooks/LOAN.CPY` use fixed-format COBOL (column-7 `*` comment markers), not free format (`-free`).
2. `COPY LOAN.CPY.` requires `-I copybooks`.
3. `bin/` is not created before linking.

Without modifying any COBOL source or copybook, compiling in fixed format succeeds cleanly:

```bash
cobc -x -I copybooks programs/LOANRATE.CBL -o /tmp/LOANRATE
```

To regenerate all baseline outputs:

```bash
python3 reference/capture_cobol_baseline.py
```

## Findings on `data/LOAN-MASTER.dat`

Running the compiled `LOANRATE` binary directly against the repository's untouched `data/LOAN-MASTER.dat` produces `reference/cobol_raw_data_output.txt`. That output shows garbled principal, rate, and term fields (`PRINCIPAL=+RT+00000250.00 RATE=000.06 TERM=5003`) because `data/LOAN-MASTER.dat` does not match the actual byte layout of `copybooks/LOAN.CPY`:
- `LOAN-ACCOUNT-NUMBER` is `PIC 9(10)` (10 bytes), but the sample rows contain 12 digits (`000000000100`), shifting `LOAN-TYPE` and every subsequent field right by 2 bytes.
- `PRINCIPAL-AMOUNT` (`PIC S9(11)V99`) and `OUTSTANDING-BALANCE` (`PIC S9(11)V99`) occupy 13 bytes in standard COBOL DISPLAY format (trailing overpunch sign), whereas the sample file includes an explicit leading `+` character.

Because of this misalignment, `reference/test_cases.json` captures the 5 intended repository loans in `LOAN.CPY`-compliant 94-byte records alongside 25 rounding, zero/minimum, high-rate/overflow, and sign boundary test cases.

## Files

- `test_cases.json`: 30 agreed test cases across repo samples, rounding boundaries, zero/minimum boundaries, overflow/wraparound cases, and signed/large principals.
- `capture_cobol_baseline.py`: Reproducible runner that compiles and executes unmodified `programs/LOANRATE.CBL`.
- `cobol_reference_outputs.json`: Exact GnuCOBOL 3.2.0 reference outputs for all 30 cases.
- `cobol_raw_data_output.txt`: Exact stdout from running `LOANRATE` directly on untouched `data/LOAN-MASTER.dat`.
