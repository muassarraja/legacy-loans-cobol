"""Python modernization of the legacy-loans-cobol payment calculator (LOANRATE.CBL)."""

from .calculator import (
    COBOL_SIZE_ERROR_MSG,
    LoanInput,
    PaymentMode,
    PaymentResult,
    calculate_monthly_payment,
    calculate_standard_payment,
)
from .cobol_record import (
    LOAN_RECORD_WIDTH,
    LoanRecord,
    decode_signed_display,
    encode_loan_record,
    encode_signed_display,
    format_cobol_display,
    format_cobol_output_line,
    parse_loan_file,
    parse_loan_record,
)

__all__ = [
    "COBOL_SIZE_ERROR_MSG",
    "LOAN_RECORD_WIDTH",
    "LoanInput",
    "LoanRecord",
    "PaymentMode",
    "PaymentResult",
    "calculate_monthly_payment",
    "calculate_standard_payment",
    "decode_signed_display",
    "encode_loan_record",
    "encode_signed_display",
    "format_cobol_display",
    "format_cobol_output_line",
    "parse_loan_file",
    "parse_loan_record",
]
