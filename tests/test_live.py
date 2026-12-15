"""One real parse against console.nace.ai. Runs with `pytest -m live` and NACE_API_KEY_LIVE."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from paperless_ngx_nace.ndi import parse_text

pytestmark = pytest.mark.live
DATA = Path(__file__).parent / "data"


@pytest.mark.parametrize(("name", "extension"), [("scanned.pdf", ".pdf"), ("receipt.png", ".png")])
def test_reads_a_scan(name: str, extension: str) -> None:
    key = os.environ.get("NACE_API_KEY_LIVE")
    if not key:
        pytest.skip("NACE_API_KEY_LIVE is not set")
    text = parse_text(DATA / name, extension, api_key=key, parse_mode="low")
    assert "Invoice 2026-1187" in text
    assert "265.00" in text
