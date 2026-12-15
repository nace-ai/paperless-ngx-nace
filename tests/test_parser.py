"""What Paperless's registry reads from the class, without a Paperless install."""

from __future__ import annotations

from importlib.metadata import entry_points

import pytest

from paperless_ngx_nace.parser import NaceParser


def test_the_entry_point_loads_the_parser_with_the_registry_attributes() -> None:
    (ep,) = [e for e in entry_points(group="paperless_ngx.parsers") if e.name == "nace"]
    parser = ep.load()
    assert parser is NaceParser
    for attr in ("name", "version", "author", "url", "supported_mime_types", "score"):
        assert hasattr(parser, attr)
    assert parser.uses_remote_service is True


def test_no_key_means_no_claim(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PAPERLESS_NACE_API_KEY", raising=False)
    assert NaceParser.score("application/pdf", "a.pdf") is None
    monkeypatch.setenv("PAPERLESS_NACE_API_KEY", "  ")
    assert NaceParser.score("application/pdf", "a.pdf") is None


def test_with_a_key_it_outranks_tesseract_for_types_ndi_reads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PAPERLESS_NACE_API_KEY", "nace_sk_FAKE_FOR_TEST")
    assert NaceParser.score("application/pdf", "a.pdf") == 20
    assert NaceParser.score("image/tiff", "a.tiff") == 20
    assert NaceParser.score("image/gif", "a.gif") is None


def test_extensions_match_tesseract_so_stored_file_names_do_not_change() -> None:
    # Paperless names files from the winning parser's map (`get_default_file_extension`).
    tesseract = {
        "application/pdf": ".pdf",
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/tiff": ".tif",
        "image/webp": ".webp",
    }
    assert NaceParser.supported_mime_types() == tesseract
