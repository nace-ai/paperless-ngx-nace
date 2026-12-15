"""Paperless-ngx parser that reads scans with Nace Document Intelligence (NDI).

Paperless imports stay inside the methods, so `ndi.py` and the class attributes can be
tested without a Paperless install.
"""

from __future__ import annotations

import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Self

from paperless_ngx_nace import __version__

if TYPE_CHECKING:
    import datetime
    from types import TracebackType

logger = logging.getLogger("paperless.parsing.nace")

# NDI Parse reads these; it refuses BMP and GIF, so Tesseract keeps those. The extensions
# match Tesseract's: Paperless names stored files from the winning parser's map.
MIME_TYPES = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/tiff": ".tif",
    "image/webp": ".webp",
}
PARSE_MODES = ("low", "medium", "high")


def api_key() -> str:
    return os.environ.get("PAPERLESS_NACE_API_KEY", "").strip()


def parse_mode() -> str:
    return os.environ.get("PAPERLESS_NACE_PARSE_MODE", "").strip().lower() or "low"


class NaceParser:
    """Text from NDI for scans and images; born-digital PDFs keep their own text."""

    name = "Nace NDI"
    version = __version__
    author = "Nace AI"
    url = "https://github.com/nace-ai/paperless-ngx-nace"
    # Lets PAPERLESS_REMOTE_OCR_MODE=workflow_only keep NDI to the workflows that ask for it.
    uses_remote_service = True

    @classmethod
    def supported_mime_types(cls) -> dict[str, str]:
        return dict(MIME_TYPES)

    @classmethod
    def score(cls, mime_type: str, filename: str, path: Path | None = None) -> int | None:
        # 20 beats Tesseract (10). Without a key the parser stays out of the way.
        if not api_key() or mime_type not in MIME_TYPES:
            return None
        return 20

    @property
    def can_produce_archive(self) -> bool:
        # shortcut: text only, no searchable archive PDF; v0.2 builds one from NDI's word boxes.
        return False

    @property
    def requires_pdf_rendition(self) -> bool:
        return False

    def __init__(self, logging_group: object = None) -> None:
        from django.conf import settings

        settings.SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
        self._tempdir = Path(tempfile.mkdtemp(prefix="paperless-", dir=settings.SCRATCH_DIR))
        self._logging_group = logging_group
        self._text: str | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        shutil.rmtree(self._tempdir, ignore_errors=True)

    def configure(self, context: object) -> None:
        pass

    def parse(self, document_path: Path, mime_type: str, *, produce_archive: bool = True) -> None:
        from documents.parsers import ParseError
        from nace_sdk import NaceError
        from paperless.config import OcrConfig
        from paperless.models import ModeChoices
        from paperless.parsers.utils import pdf_born_digital_text, post_process_text

        from paperless_ngx_nace.ndi import parse_text

        ocr_mode = OcrConfig().mode
        local_text, born_digital = (
            pdf_born_digital_text(Path(document_path), log=logger)
            if mime_type == "application/pdf"
            else (None, False)
        )
        # Same rule as Tesseract: OCR off, or a PDF that has its own text in auto mode,
        # keeps the local text and sends nothing to NDI (and bills nothing).
        if ocr_mode == ModeChoices.OFF or (ocr_mode == ModeChoices.AUTO and born_digital):
            logger.debug("NDI skipped (OCR mode %s, born-digital %s)", ocr_mode, born_digital)
            self._text = local_text or ""
            return

        mode = parse_mode()
        if mode not in PARSE_MODES:
            raise ParseError(
                f"PAPERLESS_NACE_PARSE_MODE must be one of {PARSE_MODES}, not {mode!r}"
            )
        try:
            text = parse_text(
                Path(document_path), MIME_TYPES[mime_type], api_key=api_key(), parse_mode=mode
            )
        except NaceError as e:
            raise ParseError(f"Nace NDI could not read the document: {e}") from e
        self._text = post_process_text(text) or ""

    def get_text(self) -> str:
        return self._text or ""

    def get_date(self) -> datetime.datetime | None:
        return None

    def get_archive_path(self) -> Path | None:
        return None

    def get_thumbnail(self, document_path: Path, mime_type: str) -> Path:
        from documents.parsers import encode_thumbnail_webp, make_thumbnail_from_pdf

        if mime_type.startswith("image/"):
            thumbnail = self._tempdir / "thumbnail.webp"
            encode_thumbnail_webp(Path(document_path), thumbnail)
            return thumbnail
        return make_thumbnail_from_pdf(Path(document_path), self._tempdir, self._logging_group)

    def get_page_count(self, document_path: Path, mime_type: str) -> int | None:
        if mime_type != "application/pdf":
            return None
        from paperless.parsers.utils import get_page_count_for_pdf

        return get_page_count_for_pdf(Path(document_path), log=logger)

    def extract_metadata(self, document_path: Path, mime_type: str) -> list:
        if mime_type != "application/pdf":
            return []
        from paperless.parsers.utils import extract_pdf_metadata

        return extract_pdf_metadata(Path(document_path), log=logger)
