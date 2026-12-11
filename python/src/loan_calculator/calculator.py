"""Decimal loan payment calculator emulating programs/LOANRATE.CBL."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP, localcontext
from enum import Enum

COBOL_SIZE_ERROR_MSG = "SIZE ERROR IN PAYMENT CALC"
_MONTHLY_PAYMENT_LIMIT = Decimal("1000000000")  # PIC S9(9)V99 max magnitude < 10^9
_CENTS = Decimal("0.01")


class PaymentMode(str, Enum):
    """Calculation mode: exact COBOL truncation semantics or standard half-up rounding."""

    COBOL_EXACT = "cobol"
    STANDARD = "standard"


@dataclass(frozen=True)
class LoanInput:
    """Inputs to the loan monthly payment calculation."""

    principal: Decimal
    annual_rate_pct: Decimal
    term_months: int

    def __post_init__(self) -> None:
        if not isinstance(self.principal, Decimal):
            object.__setattr__(self, "principal", Decimal(str(self.principal)))
        if not isinstance(self.annual_rate_pct, Decimal):
            object.__setattr__(self, "annual_rate_pct", Decimal(str(self.annual_rate_pct)))
        if not isinstance(self.term_months, int) or isinstance(self.term_months, bool):
            raise TypeError("term_months must be an integer")


@dataclass(frozen=True)
class PaymentResult:
    """Result of a monthly payment calculation."""

    monthly_payment: Decimal | None
    error_message: str | None = None
    mode: PaymentMode = PaymentMode.COBOL_EXACT
    ws_monthly_rate: Decimal | None = None
    ws_rate_factor: Decimal | None = None
    ws_numerator: Decimal | None = None
    ws_denominator: Decimal | None = None

    @property
    def ok(self) -> bool:
        return self.error_message is None and self.monthly_payment is not None


def _cobol_truncate(value: Decimal, int_digits: int, frac_digits: int) -> Decimal:
    """Emulate COBOL fixed-point storage without ROUNDED or ON SIZE ERROR.

    Fractional digits beyond frac_digits are truncated toward zero, and integer
    digits beyond int_digits are truncated on the left (modulo 10**int_digits).
    """
    quantum = Decimal(10) ** (-frac_digits)
    truncated = value.quantize(quantum, rounding=ROUND_DOWN)
    modulus = Decimal(10) ** int_digits
    magnitude = abs(truncated) % modulus
    return -magnitude if truncated < 0 else magnitude


def calculate_monthly_payment(
    principal: Decimal | str | int,
    annual_rate_pct: Decimal | str | int,
    term_months: int,
    *,
    mode: PaymentMode = PaymentMode.COBOL_EXACT,
) -> PaymentResult:
    """Compute monthly loan payment.

    In PaymentMode.COBOL_EXACT (default), reproduces LOANRATE.CBL paragraph
    1000-CALCULATE-PAYMENT including intermediate PIC field truncation and
    ON SIZE ERROR handling.

    In PaymentMode.STANDARD, computes high-precision Decimal amortization
    rounded with ROUND_HALF_UP to two decimal places, handling 0% interest
    as principal / term_months.
    """
    loan = LoanInput(
        principal=Decimal(str(principal)),
        annual_rate_pct=Decimal(str(annual_rate_pct)),
        term_months=term_months,
    )
    if mode is PaymentMode.STANDARD:
        return calculate_standard_payment(
            loan.principal, loan.annual_rate_pct, loan.term_months
        )

    with localcontext() as ctx:
        ctx.prec = 50
        # PIC 9(3)V9(8)
        ws_monthly_rate = _cobol_truncate(loan.annual_rate_pct / Decimal(1200), 3, 8)
        # PIC 9(5)V9(8) — no ON SIZE ERROR in LOANRATE.CBL
        ws_rate_factor = _cobol_truncate(
            (Decimal(1) + ws_monthly_rate) ** loan.term_months, 5, 8
        )
        # PIC S9(13)V9(8)
        ws_numerator = _cobol_truncate(
            loan.principal * ws_monthly_rate * ws_rate_factor, 13, 8
        )
        # PIC S9(13)V9(8)
        ws_denominator = _cobol_truncate(ws_rate_factor - Decimal(1), 13, 8)

        if ws_denominator == 0:
            return PaymentResult(
                monthly_payment=None,
                error_message=COBOL_SIZE_ERROR_MSG,
                mode=PaymentMode.COBOL_EXACT,
                ws_monthly_rate=ws_monthly_rate,
                ws_rate_factor=ws_rate_factor,
                ws_numerator=ws_numerator,
                ws_denominator=ws_denominator,
            )

        raw_payment = (ws_numerator / ws_denominator).quantize(
            _CENTS, rounding=ROUND_DOWN
        )
        if abs(raw_payment) >= _MONTHLY_PAYMENT_LIMIT:
            return PaymentResult(
                monthly_payment=None,
                error_message=COBOL_SIZE_ERROR_MSG,
                mode=PaymentMode.COBOL_EXACT,
                ws_monthly_rate=ws_monthly_rate,
                ws_rate_factor=ws_rate_factor,
                ws_numerator=ws_numerator,
                ws_denominator=ws_denominator,
            )

        return PaymentResult(
            monthly_payment=raw_payment,
            error_message=None,
            mode=PaymentMode.COBOL_EXACT,
            ws_monthly_rate=ws_monthly_rate,
            ws_rate_factor=ws_rate_factor,
            ws_numerator=ws_numerator,
            ws_denominator=ws_denominator,
        )


def calculate_standard_payment(
    principal: Decimal | str | int,
    annual_rate_pct: Decimal | str | int,
    term_months: int,
) -> PaymentResult:
    """Compute monthly loan payment using high-precision Decimal math and ROUND_HALF_UP."""
    p = Decimal(str(principal))
    rate_pct = Decimal(str(annual_rate_pct))

    if term_months <= 0:
        return PaymentResult(
            monthly_payment=None,
            error_message="TERM MUST BE POSITIVE",
            mode=PaymentMode.STANDARD,
        )

    with localcontext() as ctx:
        ctx.prec = 50
        if rate_pct == 0:
            payment = (p / Decimal(term_months)).quantize(_CENTS, rounding=ROUND_HALF_UP)
            return PaymentResult(
                monthly_payment=payment,
                error_message=None,
                mode=PaymentMode.STANDARD,
            )

        monthly_rate = rate_pct / Decimal(1200)
        factor = (Decimal(1) + monthly_rate) ** term_months
        payment = (p * monthly_rate * factor / (factor - Decimal(1))).quantize(
            _CENTS, rounding=ROUND_HALF_UP
        )
        return PaymentResult(
            monthly_payment=payment,
            error_message=None,
            mode=PaymentMode.STANDARD,
            ws_monthly_rate=monthly_rate,
            ws_rate_factor=factor,
        )
