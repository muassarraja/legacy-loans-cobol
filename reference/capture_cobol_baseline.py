#!/usr/bin/env python3
"""Compile and run the unmodified COBOL LOANRATE program to capture reference outputs.

Outputs written:
  - reference/cobol_reference_outputs.json: structured reference outputs for all
    agreed test cases in reference/test_cases.json.
  - reference/cobol_raw_data_output.txt: exact stdout from running LOANRATE
    directly against the repository's untouched data/LOAN-MASTER.dat file.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REF_DIR = REPO_ROOT / "reference"
TEST_CASES_PATH = REF_DIR / "test_cases.json"
REF_OUTPUT_PATH = REF_DIR / "cobol_reference_outputs.json"
RAW_DATA_OUTPUT_PATH = REF_DIR / "cobol_raw_data_output.txt"

SUCCESS_RE = re.compile(
    r"^LOAN\s+(?P<loan_id>\d{12})\s+"
    r"PRINCIPAL=(?P<principal>\S+)\s+"
    r"RATE=(?P<rate>\S+)\s+"
    r"TERM=(?P<term>\d{4})\s+"
    r"PAYMENT=\s*(?P<payment>\$[\d,]+\.\d{2})\s*$"
)
ERROR_RE = re.compile(
    r"^LOAN\s+(?P<loan_id>\d{12})\s+ERROR:\s*(?P<error>.+?)\s*$"
)


def encode_signed_display(cents: int, width: int) -> str:
    """Encode a signed integer into GnuCOBOL ASCII DISPLAY format (trailing overpunch)."""
    digits = f"{abs(cents):0{width}d}"
    if len(digits) > width:
        raise ValueError(f"Value {cents} exceeds PIC width {width}")
    if cents < 0:
        # GnuCOBOL default ASCII signed DISPLAY overpunch: '0'..'9' -> 'p'..'y' (0x70 + digit)
        return digits[:-1] + chr(0x70 + int(digits[-1]))
    return digits


def build_loan_record(case: dict) -> str:
    """Serialize a test case into a 94-byte LOAN-FILE-RECORD matching copybooks/LOAN.CPY."""
    principal_cents = int((Decimal(case["principal"]) * 100).to_integral_exact())
    rate_bp = int((Decimal(case["annual_rate_pct"]) * 100).to_integral_exact())
    term = int(case["term_months"])
    loan_id = int(case["loan_id"])
    account_number = int(case["account_number"])
    loan_type = str(case["loan_type"])

    record = (
        f"{loan_id:012d}"
        f"{account_number:010d}"
        f"{loan_type:<4s}"
        f"{encode_signed_display(principal_cents, 13)}"
        f"{rate_bp:05d}"
        f"{term:04d}"
        f"{0:011d}"
        f"{encode_signed_display(principal_cents, 13)}"
        f"A"
        f"20200101"
        f"20500101"
        f"  "
        f"   "  # pad 91-byte LOAN-RECORD to 94-byte LOAN-FILE-RECORD
    )
    if len(record) != 94:
        raise AssertionError(f"Expected 94-byte record, got {len(record)}")
    return record


def compile_loanrate(output_bin: Path) -> str:
    """Compile unmodified programs/LOANRATE.CBL in fixed format and return compiler version."""
    version_out = subprocess.check_output(["cobc", "--version"], text=True).splitlines()[0]
    subprocess.run(
        [
            "cobc",
            "-x",
            "-I",
            str(REPO_ROOT / "copybooks"),
            str(REPO_ROOT / "programs" / "LOANRATE.CBL"),
            "-o",
            str(output_bin),
        ],
        check=True,
    )
    return version_out


def parse_output_line(line: str) -> dict:
    """Parse a single stdout line produced by LOANRATE."""
    err_match = ERROR_RE.match(line)
    if err_match:
        return {
            "status": "error",
            "loan_id": int(err_match.group("loan_id")),
            "error_message": err_match.group("error"),
            "payment_display": None,
            "payment_decimal": None,
            "raw_line": line.rstrip(),
        }
    ok_match = SUCCESS_RE.match(line)
    if ok_match:
        display = ok_match.group("payment")
        numeric = display.replace("$", "").replace(",", "")
        return {
            "status": "ok",
            "loan_id": int(ok_match.group("loan_id")),
            "error_message": None,
            "payment_display": display,
            "payment_decimal": numeric,
            "raw_line": line.rstrip(),
        }
    raise ValueError(f"Unrecognized LOANRATE output line: {line!r}")


def main() -> None:
    test_suite = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
    cases = test_suite["cases"]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        binary = tmp_path / "LOANRATE"
        compiler_version = compile_loanrate(binary)

        # 1. Run unmodified LOANRATE directly against untouched data/LOAN-MASTER.dat
        raw_repo_out = subprocess.check_output(
            [str(binary)], cwd=REPO_ROOT / "data", text=True
        )
        RAW_DATA_OUTPUT_PATH.write_text(raw_repo_out, encoding="utf-8")

        # 2. Run unmodified LOANRATE against LOAN.CPY-compliant test matrix
        dat_path = tmp_path / "LOAN-MASTER.dat"
        dat_lines = [build_loan_record(case) for case in cases]
        dat_path.write_text("\n".join(dat_lines) + "\n", encoding="utf-8")

        matrix_out = subprocess.check_output([str(binary)], cwd=tmp_path, text=True)
        out_lines = matrix_out.splitlines()
        if len(out_lines) != len(cases):
            raise RuntimeError(
                f"Expected {len(cases)} output lines from LOANRATE, got {len(out_lines)}"
            )

        results = []
        for case, line in zip(cases, out_lines):
            parsed = parse_output_line(line)
            results.append(
                {
                    "id": case["id"],
                    "category": case["category"],
                    "input": {
                        "loan_id": case["loan_id"],
                        "account_number": case["account_number"],
                        "loan_type": case["loan_type"],
                        "principal": case["principal"],
                        "annual_rate_pct": case["annual_rate_pct"],
                        "term_months": case["term_months"],
                    },
                    "cobol_output": parsed,
                }
            )

        payload = {
            "schema_version": 1,
            "compiler": compiler_version,
            "compile_command": "cobc -x -I copybooks programs/LOANRATE.CBL -o <bin>",
            "source_program": "programs/LOANRATE.CBL",
            "copybook": "copybooks/LOAN.CPY",
            "total_cases": len(results),
            "results": results,
        }
        REF_OUTPUT_PATH.write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Captured {len(results)} COBOL reference outputs using {compiler_version}")


if __name__ == "__main__":
    main()
