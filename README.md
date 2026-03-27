# legacy-loans-cobol

COBOL loan processing system — the mainframe component of the banking platform migration.

## Overview

This repository contains the legacy COBOL programs that handle loan origination, payment calculation, and amortisation schedule generation. These programs currently run on the mainframe and are being migrated to modern Java services.

## Repository Structure

```
legacy-loans-cobol/
├── copybooks/          # Shared record layouts
│   ├── LOAN.CPY        # Loan master record (94-byte fixed width)
│   └── BORROWER.CPY    # Borrower information record
├── programs/           # COBOL source programs
│   ├── LOANPROC.CBL    # Loan application processor (main batch job)
│   ├── LOANRATE.CBL    # Payment calculator (amortisation formula)
│   └── LOANPYMT.CBL    # Payment schedule generator
├── data/               # Data files
│   ├── LOAN-MASTER.dat # Loan master file (94-char fixed-width records)
│   ├── LOAN-INPUT.dat  # Loan application input
│   └── LOAN-OUTPUT.dat # Processing results output
└── jcl/                # Job Control Language
    └── LOANPROC.JCL    # Batch job to run LOANPROC
```

## Programs

### LOANPROC.CBL — Loan Application Processor
Reads loan applications from `LOAN-INPUT.dat`, validates the borrower's credit score (minimum 600), calculates the monthly payment using the standard amortisation formula, and writes approved loans to `LOAN-MASTER.dat`. Rejected and approved results are written to `LOAN-OUTPUT.dat`.

### LOANRATE.CBL — Payment Calculator
Standalone payment calculator. Reads loans from the master file and computes the monthly payment using:

```
M = P × [r(1+r)^n] / [(1+r)^n − 1]
```

where P = principal, r = monthly interest rate, n = term in months.

### LOANPYMT.CBL — Payment Schedule Generator
Generates a full amortisation schedule for each loan, showing per-period interest portion, principal portion, and remaining balance.

## Copybook Field Mapping

> **Critical:** The field widths in `LOAN.CPY` are mirrored exactly in
> `banking-java-gateway/src/.../bridge/LoanCobolAdapter.java`.
> Any change to the copybook layout **must** be coordinated with the Java gateway.

| COBOL Field            | PIC Clause      | Width | Java Field (`LoanCobolAdapter`) |
|------------------------|-----------------|-------|---------------------------------|
| `LOAN-ID`              | `9(12)`         | 12    | `loanId`                        |
| `LOAN-ACCOUNT-NUMBER`  | `9(10)`         | 10    | `accountNumber`                 |
| `LOAN-TYPE`            | `X(4)`          | 4     | `loanType`                      |
| `PRINCIPAL-AMOUNT`     | `S9(11)V99`     | 14    | `principalAmount`               |
| `INTEREST-RATE`        | `9(3)V99`       | 5     | `interestRate`                  |
| `LOAN-TERM-MONTHS`     | `9(4)`          | 4     | `termMonths`                    |
| `MONTHLY-PAYMENT`      | `S9(9)V99`      | 12    | `monthlyPayment`                |
| `OUTSTANDING-BALANCE`  | `S9(11)V99`     | 14    | `outstandingBalance`            |
| `LOAN-STATUS`          | `X(1)`          | 1     | `loanStatus`                    |
| `ORIGINATION-DATE`     | `9(8)`          | 8     | `originationDate`               |
| `MATURITY-DATE`        | `9(8)`          | 8     | `maturityDate`                  |
| `FILLER`               | `X(2)`          | 2     | *(padding)*                     |
| **Total**              |                 | **94**|                                 |

## Field width cross-references

The following external files depend on field widths defined in this repo's copybooks:

| Field | PIC Clause | Dependent file | Repo |
|---|---|---|---|
| `LOAN-ACCOUNT-NUMBER` | `PIC 9(10)` | `LoanCobolAdapter.java` | `banking-java-gateway` |
| `LOAN-ACCOUNT-NUMBER` | `PIC 9(10)` | `LoanApplication.java` `@Size(min=10, max=10)` | `banking-java-gateway` |
| `LOAN-ACCOUNT-NUMBER` | `PIC 9(10)` | `LoanApplicationEvent.avsc` `accountNumber` | `banking-kafka-schemas` |
| `LOAN-ACCOUNT-NUMBER` | `PIC 9(10)` | `loan_consumer.py` `len(account_number) != 10` | `banking-notifications-service` |
| `LOAN-ACCOUNT-NUMBER` | `PIC 9(10)` | `V2__add_loan_cache.sql` `CHAR(10)` | `banking-infrastructure` |
| `LOAN-ID` | `PIC 9(12)` | `LoanCobolAdapter.java` | `banking-java-gateway` |
| `LOAN-ID` | `PIC 9(12)` | `V2__add_loan_cache.sql` `CHAR(12)` | `banking-infrastructure` |
| `PRINCIPAL-AMOUNT` | `PIC S9(11)V99` | `LoanCobolAdapter.java` | `banking-java-gateway` |
| `INTEREST-RATE` | `PIC 9(3)V99` | `LoanCobolAdapter.java` | `banking-java-gateway` |
| `LOAN-TERM-MONTHS` | `PIC 9(4)` | `LoanCobolAdapter.java` | `banking-java-gateway` |
| `OUTSTANDING-BALANCE` | `PIC S9(11)V99` | `LoanCobolAdapter.java` | `banking-java-gateway` |

> **⚠️ Critical cross-repo dependency:** `LOAN-ACCOUNT-NUMBER PIC 9(10)` in `LOAN.CPY` must always match the width of `ACCOUNT-NUMBER PIC 9(10)` in `legacy-accounts-cobol/copybooks/ACCOUNT.CPY`. Additionally, `LOAN.CPY` field widths are mirrored as constants in `banking-java-gateway/src/main/java/com/demo/banking/bridge/LoanCobolAdapter.java`.

## Role in Migration

This COBOL system is the source-of-truth for loan processing logic. The `banking-java-gateway` project reads the same fixed-width data files and translates COBOL record layouts into Java objects via `LoanCobolAdapter`. The migration goal is to replace these batch COBOL programs with equivalent Java services while maintaining byte-level compatibility with the existing data files during the transition period.
