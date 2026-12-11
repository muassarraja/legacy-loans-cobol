"""Fixed-width LOAN.CPY record parser, encoder, and LOANRATE display formatter."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .calculator import PaymentResult

LOAN_RECORD_WIDTH = 94

# GnuCOBOL default ASCII signed DISPLAY overpunch on trailing digit: 'p'..'y' -> -0..-9
_ASCII_NEG_OVERPUNCH = {chr(0x70 + d): str(d) for d in range(10)}
_ASCII_NEG_ENCODE = {str(d): chr(0x70 + d) for d in range(10)}


@dataclass(frozen=True)
class LoanRecord:
    """Structured representation of copybooks/LOAN.CPY (91 defined bytes, 94-byte file record)."""

    loan_id: int
    account_number: int
    loan_type: str
    principal: Decimal
    annual_rate_pct: Decimal
    term_months: int
    monthly_payment: Decimal = Decimal("0.00")
    outstanding_balance: Decimal = Decimal("0.00")
    loan_status: str = "A"
    origination_date: str = "20200101"
    maturity_date: str = "20500101"


def decode_signed_display(raw: str, scale: int = 2) -> Decimal:
    """Decode a COBOL DISPLAY PIC S9(n)V9(scale) field (unsigned or trailing ASCII overpunch)."""
    if not raw:
        raise ValueError("Empty numeric field")
    negative = False
    last = raw[-1]
    if last in _ASCII_NEG_OVERPUNCH:
        negative = True
        digits = raw[:-1] + _ASCII_NEG_OVERPUNCH[last]
    elif raw[0] in "+-":
        negative = raw[0] == "-"
        digits = raw[1:]
    else:
        digits = raw

    if not digits.isdigit():
        raise ValueError(f"Non-numeric COBOL DISPLAY field: {raw!r}")

    value = Decimal(int(digits)) / (Decimal(10) ** scale)
    return -value if negative else value


def encode_signed_display(value: Decimal, total_digits: int, scale: int = 2) -> str:
    """Encode a Decimal into GnuCOBOL ASCII DISPLAY format (trailing overpunch for negative)."""
    scaled = int((value * (Decimal(10) ** scale)).to_integral_exact())
    digits = f"{abs(scaled):0{total_digits}d}"
    if len(digits) > total_digits:
        raise ValueError(f"Value {value} exceeds PIC width {total_digits}")
    if scaled < 0:
        return digits[:-1] + _ASCII_NEG_ENCODE[digits[-1]]
    return digits


def parse_loan_record(line: str) -> LoanRecord:
    """Parse a 91- or 94-byte LOAN.CPY fixed-width record."""
    raw = line.rstrip("\r\n")
    if len(raw) < 91:
        raise ValueError(f"LOAN.CPY record too short ({len(raw)} bytes, need at least 91)")

    return LoanRecord(
        loan_id=int(raw[0:12]),
        account_number=int(raw[12:22]),
        loan_type=raw[22:26],
        principal=decode_signed_display(raw[26:39], scale=2),
        annual_rate_pct=Decimal(int(raw[39:44])) / Decimal(100),
        term_months=int(raw[44:48]),
        monthly_payment=decode_signed_display(raw[48:59], scale=2),
        outstanding_balance=decode_signed_display(raw[59:72], scale=2),
        loan_status=raw[72:73],
        origination_date=raw[73:81],
        maturity_date=raw[81:89],
    )


def encode_loan_record(record: LoanRecord) -> str:
    """Serialize a LoanRecord to a 94-byte LOAN-FILE-RECORD matching LOAN.CPY."""
    rate_bp = int((record.annual_rate_pct * 100).to_integral_exact())
    encoded = (
        f"{record.loan_id:012d}"
        f"{record.account_number:010d}"
        f"{record.loan_type:<4s}"
        f"{encode_signed_display(record.principal, 13, scale=2)}"
        f"{rate_bp:05d}"
        f"{record.term_months:04d}"
        f"{encode_signed_display(record.monthly_payment, 11, scale=2)}"
        f"{encode_signed_display(record.outstanding_balance, 13, scale=2)}"
        f"{record.loan_status:1s}"
        f"{record.origination_date:8s}"
        f"{record.maturity_date:8s}"
        f"  "
        f"   "
    )
    if len(encoded) != LOAN_RECORD_WIDTH:
        raise AssertionError(f"Expected {LOAN_RECORD_WIDTH} bytes, got {len(encoded)}")
    return encoded


def parse_loan_file(path: str | Path) -> list[LoanRecord]:
    """Read all non-empty fixed-width LOAN.CPY records from a file."""
    records: list[LoanRecord] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip("\r\n"):
                records.append(parse_loan_record(line))
    return records


def format_cobol_display(amount: Decimal) -> str:
    """Format a Decimal matching COBOL PIC $$$,$$$,$$9.99 (14 chars, unsigned magnitude)."""
    return f"${abs(amount):,.2f}".rjust(14)


def format_cobol_output_line(record: LoanRecord, result: PaymentResult) -> str:
    """Format a LOANRATE.CBL 0300-DISPLAY-RESULT output line."""
    if not result.ok or result.monthly_payment is None:
        return f"LOAN {record.loan_id:012d} ERROR: {result.error_message}"

    sign = "-" if record.principal < 0 else "+"
    principal_str = f"{sign}{abs(record.principal):014.2f}"
    rate_str = f"{record.annual_rate_pct:06.2f}"
    term_str = f"{record.term_months:04d}"
    payment_str = format_cobol_display(result.monthly_payment)
    return (
        f"LOAN {record.loan_id:012d}"
        f" PRINCIPAL={principal_str}"
        f" RATE={rate_str}"
        f" TERM={term_str}"
        f" PAYMENT={payment_str}"
    )
