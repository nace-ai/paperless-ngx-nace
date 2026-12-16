"""One NDI parse: upload the file, read it as text, then delete the job and the file."""

from __future__ import annotations

import logging
import re
import tempfile
import uuid
from pathlib import Path

from nace_sdk import NaceClient, NaceError, NaceJobFailedError, UploadedFile

from paperless_ngx_nace import __version__

CLIENT_NAME = f"paperless-ngx-nace/{__version__}"
UPLOAD_FOLDER = "paperless-ngx-nace"
CREATE_WAIT_SECONDS = 60
JOB_TIMEOUT_SECONDS = 600

logger = logging.getLogger("paperless.parsing.nace")


def parse_text(
    path: Path,
    extension: str,
    *,
    api_key: str,
    parse_mode: str,
    pdf_to: Path | None = None,
    spreadsheet: bool = False,
    client: NaceClient | None = None,
) -> str:
    """Return the document's text. Raises `nace_sdk.NaceError` when NDI can't read it.

    With `pdf_to`, also save the PDF NDI converted an office file to (Word, PowerPoint).
    A `spreadsheet` is read as Markdown: NDI's text output stops at 50,000 cells, without
    saying so, and Markdown keeps every row.
    """
    output = (
        {"formats": ["markdown"], "table_format": "markdown", "include_page_markers": False}
        if spreadsheet
        else {"formats": ["text"], "include_page_markers": False}
    )
    # A random name: the type comes from the extension, and the original name stays local.
    name = f"{uuid.uuid4().hex}{extension}"
    with client or NaceClient(api_key=api_key, client_info=CLIENT_NAME) as nace:
        uploaded = nace.documents.upload(path, path=f"{UPLOAD_FOLDER}/{name}", file_name=name)
        job_id = None
        try:
            job = nace.documents.parse(
                uploaded.as_source(),
                parse_mode=parse_mode,
                output=output,
                wait_seconds=CREATE_WAIT_SECONDS,
            )
            job_id = job.job_id
            if not job.is_terminal:
                job = nace.jobs.wait(job_id, timeout=JOB_TIMEOUT_SECONDS)
            if job.status != "succeeded":
                raise NaceJobFailedError(job)
            document = job.result["document"]
            if pdf_to is not None:
                converted = job.result.get("converted_pdf_url")
                if not converted:
                    raise NaceError(f"NDI job {job_id} returned no converted PDF.")
                nace.jobs.download(job_id, converted, pdf_to)
            if spreadsheet:
                # Over 1 MiB each sheet holds a preview and links its full Markdown.
                sheets = (document.get("spreadsheet") or {}).get("sheets") or []
                links = [sheet["content_url"] for sheet in sheets if sheet.get("content_url")]
                if links:
                    return table_text("\n\n".join(_download(nace, job_id, u) for u in links))
                return table_text(document.get("markdown") or "")
            if document.get("content_url"):
                # Over 1 MiB the text is a preview; the link holds the full Markdown.
                return _download(nace, job_id, document["content_url"])
            return document.get("text") or ""
        finally:
            _delete(nace, job_id, uploaded)


def table_text(markdown: str) -> str:
    """Markdown tables as tab-separated rows, and headings as plain lines."""
    lines = []
    for line in markdown.splitlines():
        row = line.strip()
        if row.startswith("|") and row.endswith("|") and len(row) > 1:
            if re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", row):
                continue
            cells = re.split(r"(?<!\\)\|", row[1:-1])
            line = "\t".join(cell.strip().replace("\\|", "|") for cell in cells)
        else:
            line = re.sub(r"^#{1,6}\s+", "", line)
        lines.append(line)
    return "\n".join(lines)


def _download(nace: NaceClient, job_id: str, url: str) -> str:
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "content.md"
        nace.jobs.download(job_id, url, target)
        return target.read_text(encoding="utf-8")


def _delete(nace: NaceClient, job_id: str | None, uploaded: UploadedFile) -> None:
    # Jobs and files are kept until deleted; deleting a running job cancels it unbilled.
    if job_id is not None:
        try:
            nace.jobs.delete(job_id)
        except Exception:
            logger.warning("Could not delete NDI job %s", job_id, exc_info=True)
    try:
        nace.documents.delete_file(uploaded.workspace_id, uploaded.file_id)
    except Exception:
        logger.warning("Could not delete NDI file %s", uploaded.file_id, exc_info=True)
