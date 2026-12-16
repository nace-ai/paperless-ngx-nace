"""Real parses against console.nace.ai. Runs with `pytest -m live` and NACE_API_KEY_LIVE."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from paperless_ngx_nace.ndi import parse_text

pytestmark = pytest.mark.live
DATA = Path(__file__).parent / "data"


@pytest.fixture
def key() -> str:
    key = os.environ.get("NACE_API_KEY_LIVE")
    if not key:
        pytest.skip("NACE_API_KEY_LIVE is not set")
    return key


@pytest.mark.parametrize(
    ("name", "mode", "converted"),
    [
        ("scanned.pdf", "low", False),
        ("receipt.png", "low", False),
        ("invoice.docx", "low", True),
        ("invoice.pptx", "high", True),
        ("invoice.xlsx", "low", False),
        ("invoice.html", "low", False),
        ("invoice.eml", "low", False),
    ],
)
def test_reads_each_format(key: str, tmp_path: Path, name: str, mode: str, converted: bool) -> None:
    pdf = tmp_path / "converted.pdf" if converted else None
    suffix = Path(name).suffix
    text = parse_text(
        DATA / name, suffix, api_key=key, parse_mode=mode, pdf_to=pdf, spreadsheet=suffix == ".xlsx"
    )
    assert "2026-1187" in text
    assert "265" in text
    if pdf:
        assert pdf.read_bytes().startswith(b"%PDF-")
