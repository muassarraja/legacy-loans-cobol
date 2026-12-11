"""Parity test suite comparing Python loan_calculator against COBOL LOANRATE outputs."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest

from loan_calculator import (
    LoanRecord,
    PaymentMode,
    calculate_monthly_payment,
    encode_loan_record,
    format_cobol_display,
    format_cobol_output_line,
)
from loan_calculator.cli import main as cli_main

REPO_ROOT = Path(__file__).resolve().parents[2]
REF_OUTPUTS_PATH = REPO_ROOT / "reference" / "cobol_reference_outputs.json"


def _load_reference_cases() -> list[dict]:
    payload = json.loads(REF_OUTPUTS_PATH.read_text(encoding="utf-8"))
    return payload["results"]


REFERENCE_CASES = _load_reference_cases()


def _record_from_case(case: dict) -> LoanRecord:
    inp = case["input"]
    principal = Decimal(inp["principal"])
    return LoanRecord(
        loan_id=int(inp["loan_id"]),
        account_number=int(inp["account_number"]),
        loan_type=str(inp["loan_type"]),
        principal=principal,
        annual_rate_pct=Decimal(inp["annual_rate_pct"]),
        term_months=int(inp["term_months"]),
        outstanding_balance=principal,
    )


@pytest.mark.parametrize("case", REFERENCE_CASES, ids=[c["id"] for c in REFERENCE_CASES])
def test_library_matches_cobol_reference(case: dict) -> None:
    inp = case["input"]
    expected = case["cobol_output"]

    res = calculate_monthly_payment(
        Decimal(inp["principal"]),
        Decimal(inp["annual_rate_pct"]),
        int(inp["term_months"]),
        mode=PaymentMode.COBOL_EXACT,
    )

    if expected["status"] == "error":
        assert not res.ok
        assert res.monthly_payment is None
        assert res.error_message == expected["error_message"]
    else:
        assert res.ok
        assert res.monthly_payment is not None
        assert format_cobol_display(res.monthly_payment).strip() == expected["payment_display"]
        assert abs(res.monthly_payment) == Decimal(expected["payment_decimal"])

    rec = _record_from_case(case)
    assert format_cobol_output_line(rec, res) == expected["raw_line"]


def test_cli_batch_matches_all_cobol_reference_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    dat_file = tmp_path / "LOAN-MASTER.dat"
    records = [_record_from_case(case) for case in REFERENCE_CASES]
    dat_file.write_text(
        "\n".join(encode_loan_record(rec) for rec in records) + "\n",
        encoding="utf-8",
    )

    rc = cli_main(["--file", str(dat_file)])
    assert rc == 0
    cli_lines = capsys.readouterr().out.splitlines()
    expected_lines = [case["cobol_output"]["raw_line"] for case in REFERENCE_CASES]
    assert cli_lines == expected_lines


@pytest.mark.skipif(shutil.which("cobc") is None, reason="GnuCOBOL (cobc) not installed")
def test_live_cobol_execution_matches_python_cli(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    binary = tmp_path / "LOANRATE"
    subprocess.run(
        [
            "cobc",
            "-x",
            "-I",
            str(REPO_ROOT / "copybooks"),
            str(REPO_ROOT / "programs" / "LOANRATE.CBL"),
            "-o",
            str(binary),
        ],
        check=True,
    )

    dat_file = tmp_path / "LOAN-MASTER.dat"
    records = [_record_from_case(case) for case in REFERENCE_CASES]
    dat_file.write_text(
        "\n".join(encode_loan_record(rec) for rec in records) + "\n",
        encoding="utf-8",
    )

    cobol_lines = [
        line.rstrip()
        for line in subprocess.check_output([str(binary)], cwd=tmp_path, text=True).splitlines()
    ]
    rc = cli_main(["--file", str(dat_file)])
    assert rc == 0
    python_lines = capsys.readouterr().out.splitlines()
    assert python_lines == cobol_lines


def test_standard_mode_diverges_from_cobol_on_known_truncation_cases() -> None:
    # Half-cent boundary: 10001.00 * 1.005 = 10051.005
    cobol_half = calculate_monthly_payment("10001.00", "6.00", 1, mode=PaymentMode.COBOL_EXACT)
    std_half = calculate_monthly_payment("10001.00", "6.00", 1, mode=PaymentMode.STANDARD)
    assert cobol_half.monthly_payment == Decimal("10051.00")
    assert std_half.monthly_payment == Decimal("10051.01")

    # 0% interest: COBOL triggers SIZE ERROR, standard computes P / n
    cobol_zero = calculate_monthly_payment("10000.00", "0.00", 12, mode=PaymentMode.COBOL_EXACT)
    std_zero = calculate_monthly_payment("10000.00", "0.00", 12, mode=PaymentMode.STANDARD)
    assert not cobol_zero.ok
    assert std_zero.ok and std_zero.monthly_payment == Decimal("833.33")
