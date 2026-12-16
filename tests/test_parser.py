"""What Paperless's registry reads from the class, without a Paperless install."""

from __future__ import annotations

from importlib.metadata import entry_points

import pytest

from paperless_ngx_nace import parser as nace
from paperless_ngx_nace.parser import NaceOfficeParser, NaceParser


@pytest.mark.parametrize(("name", "cls"), [("nace", NaceParser), ("nace_office", NaceOfficeParser)])
def test_the_entry_points_load_the_parsers_with_the_registry_attributes(name, cls) -> None:
    (ep,) = [e for e in entry_points(group="paperless_ngx.parsers") if e.name == name]
    parser = ep.load()
    assert parser is cls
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


DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def test_office_files_go_to_ndi_only_when_tika_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PAPERLESS_NACE_API_KEY", "nace_sk_FAKE_FOR_TEST")
    monkeypatch.setattr(nace, "tika_enabled", lambda: False)
    for mime in NaceOfficeParser.supported_mime_types():
        assert NaceOfficeParser.score(mime, "a") == 20, mime
    monkeypatch.setattr(nace, "tika_enabled", lambda: True)
    assert NaceOfficeParser.score(DOCX, "a.docx") is None
    assert NaceOfficeParser.score("message/rfc822", "a.eml") is None
    # Paperless has no HTML parser, so NDI keeps HTML with Tika on.
    assert NaceOfficeParser.score("text/html", "a.html") == 20


def test_office_parser_needs_a_key_and_its_own_types(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(nace, "tika_enabled", lambda: False)
    monkeypatch.delenv("PAPERLESS_NACE_API_KEY", raising=False)
    assert NaceOfficeParser.score(DOCX, "a.docx") is None
    monkeypatch.setenv("PAPERLESS_NACE_API_KEY", "nace_sk_FAKE_FOR_TEST")
    assert NaceOfficeParser.score("application/pdf", "a.pdf") is None
    assert NaceOfficeParser.score("application/vnd.oasis.opendocument.text", "a.odt") is None


def test_office_extensions_match_tika_and_the_mail_parser() -> None:
    assert NaceOfficeParser.supported_mime_types() == {
        "application/msword": ".doc",
        DOCX: ".docx",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
        "text/html": ".html",
        "message/rfc822": ".eml",
    }


def test_email_header_labels_lose_their_markdown_bold() -> None:
    text = "- **From:** Harbor Lane <b@x.example>\n- **Subject:** Invoice\nKeep **this** bold"
    assert nace.email_text(text) == (
        "- From: Harbor Lane <b@x.example>\n- Subject: Invoice\nKeep **this** bold"
    )
