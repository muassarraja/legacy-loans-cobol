"""Unit tests for the Python loan_calculator library, record codec, and CLI."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from loan_calculator import (
    COBOL_SIZE_ERROR_MSG,
    LoanRecord,
    PaymentMode,
    calculate_monthly_payment,
    calculate_standard_payment,
    decode_signed_display,
    encode_loan_record,
    encode_signed_display,
    format_cobol_display,
    format_cobol_output_line,
    parse_loan_record,
)
from loan_calculator.cli import main as cli_main


def test_cobol_exact_mortgage_sample() -> None:
    res = calculate_monthly_payment(Decimal("250000.00"), Decimal("6.50"), 360)
    assert res.ok
    assert res.monthly_payment == Decimal("1580.16")


def test_standard_mode_mortgage_sample_rounds_half_up() -> None:
    res = calculate_standard_payment(Decimal("250000.00"), Decimal("6.50"), 360)
    assert res.ok
    assert res.monthly_payment == Decimal("1580.17")


def test_cobol_exact_zero_rate_triggers_size_error() -> None:
    res = calculate_monthly_payment(Decimal("10000.00"), Decimal("0.00"), 12)
    assert not res.ok
    assert res.monthly_payment is None
    assert res.error_message == COBOL_SIZE_ERROR_MSG


def test_standard_mode_zero_rate_divides_evenly() -> None:
    res = calculate_standard_payment(Decimal("12000.00"), Decimal("0.00"), 12)
    assert res.ok
    assert res.monthly_payment == Decimal("1000.00")


def test_cobol_exact_zero_term_triggers_size_error() -> None:
    res = calculate_monthly_payment(Decimal("10000.00"), Decimal("5.00"), 0)
    assert not res.ok
    assert res.error_message == COBOL_SIZE_ERROR_MSG


def test_cobol_exact_half_cent_truncates_down() -> None:
    # 10001.00 * (1 + 0.005) = 10051.005
    cobol = calculate_monthly_payment("10001.00", "6.00", 1, mode=PaymentMode.COBOL_EXACT)
    std = calculate_monthly_payment("10001.00", "6.00", 1, mode=PaymentMode.STANDARD)
    assert cobol.monthly_payment == Decimal("10051.00")
    assert std.monthly_payment == Decimal("10051.01")


def test_cobol_exact_payment_overflow_triggers_size_error() -> None:
    res = calculate_monthly_payment("99999999999.00", "12.00", 12)
    assert not res.ok
    assert res.error_message == COBOL_SIZE_ERROR_MSG


def test_signed_display_roundtrip() -> None:
    pos = encode_signed_display(Decimal("250000.00"), 13)
    assert pos == "0000025000000"
    assert decode_signed_display(pos) == Decimal("250000.00")

    neg = encode_signed_display(Decimal("-10000.00"), 13)
    assert neg == "000000100000p"
    assert decode_signed_display(neg) == Decimal("-10000.00")


def test_loan_record_roundtrip() -> None:
    rec = LoanRecord(
        loan_id=1,
        account_number=42,
        loan_type="MORT",
        principal=Decimal("250000.00"),
        annual_rate_pct=Decimal("6.50"),
        term_months=360,
        outstanding_balance=Decimal("250000.00"),
    )
    encoded = encode_loan_record(rec)
    assert len(encoded) == 94
    decoded = parse_loan_record(encoded)
    assert decoded == rec


def test_format_cobol_output_line() -> None:
    rec = LoanRecord(
        loan_id=1,
        account_number=1,
        loan_type="MORT",
        principal=Decimal("250000.00"),
        annual_rate_pct=Decimal("6.50"),
        term_months=360,
    )
    res = calculate_monthly_payment(rec.principal, rec.annual_rate_pct, rec.term_months)
    line = format_cobol_output_line(rec, res)
    assert (
        line
        == "LOAN 000000000001 PRINCIPAL=+00000250000.00 RATE=006.50 TERM=0360 PAYMENT=     $1,580.16"
    )
    assert format_cobol_display(Decimal("-860.66")) == "       $860.66"


def test_cli_single_and_json(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["--principal", "250000.00", "--rate", "6.50", "--term", "360", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "ok"
    assert payload["monthly_payment"] == "1580.16"
    assert payload["payment_display"] == "$1,580.16"


def test_cli_batch_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rec = LoanRecord(
        loan_id=3,
        account_number=3,
        loan_type="PERS",
        principal=Decimal("50000.00"),
        annual_rate_pct=Decimal("12.00"),
        term_months=36,
    )
    dat = tmp_path / "LOAN-MASTER.dat"
    dat.write_text(encode_loan_record(rec) + "\n", encoding="utf-8")

    rc = cli_main(["--file", str(dat)])
    assert rc == 0
    out = capsys.readouterr().out.strip()
    assert (
        out
        == "LOAN 000000000003 PRINCIPAL=+00000050000.00 RATE=012.00 TERM=0036 PAYMENT=     $1,660.71"
    )
