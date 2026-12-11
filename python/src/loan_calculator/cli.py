"""Command-line interface for the Python loan payment calculator."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Sequence

from .calculator import PaymentMode, calculate_monthly_payment
from .cobol_record import (
    LoanRecord,
    format_cobol_display,
    format_cobol_output_line,
    parse_loan_file,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="loan-calculator",
        description="Calculate monthly loan payments matching legacy-loans-cobol LOANRATE.CBL.",
    )
    parser.add_argument(
        "--file",
        type=Path,
        help="Path to a LOAN.CPY fixed-width LOAN-MASTER.dat file for batch processing.",
    )
    parser.add_argument("--principal", type=Decimal, help="Loan principal amount in dollars.")
    parser.add_argument("--rate", type=Decimal, help="Annual interest rate percentage (e.g. 6.50).")
    parser.add_argument("--term", type=int, help="Loan term in months.")
    parser.add_argument("--loan-id", type=int, default=1, help="Loan ID for formatted output.")
    parser.add_argument(
        "--mode",
        choices=[m.value for m in PaymentMode],
        default=PaymentMode.COBOL_EXACT.value,
        help="Calculation mode: 'cobol' (exact LOANRATE truncation, default) or 'standard' (ROUND_HALF_UP).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit structured JSON output instead of LOANRATE text lines.",
    )
    return parser


def _result_to_dict(record: LoanRecord, mode: PaymentMode) -> dict:
    res = calculate_monthly_payment(
        record.principal, record.annual_rate_pct, record.term_months, mode=mode
    )
    return {
        "loan_id": record.loan_id,
        "principal": f"{record.principal:.2f}",
        "annual_rate_pct": f"{record.annual_rate_pct:.2f}",
        "term_months": record.term_months,
        "mode": mode.value,
        "status": "ok" if res.ok else "error",
        "monthly_payment": f"{res.monthly_payment:.2f}" if res.monthly_payment is not None else None,
        "payment_display": format_cobol_display(res.monthly_payment).strip()
        if res.monthly_payment is not None
        else None,
        "error_message": res.error_message,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    mode = PaymentMode(args.mode)

    if args.file is not None:
        records = parse_loan_file(args.file)
    else:
        if args.principal is None or args.rate is None or args.term is None:
            parser.error("Provide either --file or all of --principal, --rate, and --term.")
        records = [
            LoanRecord(
                loan_id=args.loan_id,
                account_number=args.loan_id,
                loan_type="LOAN",
                principal=args.principal,
                annual_rate_pct=args.rate,
                term_months=args.term,
            )
        ]

    if args.as_json:
        payload = [_result_to_dict(rec, mode) for rec in records]
        print(json.dumps(payload[0] if args.file is None else payload, indent=2))
        return 0

    for rec in records:
        res = calculate_monthly_payment(
            rec.principal, rec.annual_rate_pct, rec.term_months, mode=mode
        )
        print(format_cobol_output_line(rec, res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
