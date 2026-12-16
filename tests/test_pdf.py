"""The plain PDF written for files NDI returns no PDF for."""

from __future__ import annotations

import re
from pathlib import Path

from paperless_ngx_nace import pdf


def pages(path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", path.read_bytes()))


def test_writes_a_pdf_with_tabs_and_control_characters_cleaned(tmp_path: Path) -> None:
    target = pdf.text_pdf("Item\tEUR\nMixer tap\t145.00\x00\x07\n", tmp_path / "a.pdf")
    assert target.read_bytes().startswith(b"%PDF-")
    assert pages(target) == 1


def test_an_empty_text_still_gives_a_page(tmp_path: Path) -> None:
    assert pages(pdf.text_pdf("", tmp_path / "a.pdf")) == 1


def test_long_text_is_cut_to_a_preview(tmp_path: Path) -> None:
    long_one = pdf.text_pdf("word " * 200_000, tmp_path / "long.pdf")
    capped = pdf.text_pdf("word " * (pdf.MAX_CHARS // 5), tmp_path / "capped.pdf")
    assert pages(long_one) - pages(capped) <= 1


def test_without_noto_non_latin1_text_does_not_fail(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(pdf, "_font", lambda: None)
    assert pages(pdf.text_pdf("Rechnung über 265 € — 東京", tmp_path / "a.pdf")) == 1
