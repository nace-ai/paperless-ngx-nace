"""`parse_text` against the fake NDI service."""

from __future__ import annotations

import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest
from nace_sdk import NaceError, NaceJobFailedError

from paperless_ngx_nace.ndi import parse_text, table_text
from tests.fakes import FILE_ID, NACE_KEY, FakeNdi, recorded, with_status

SCAN = Path(__file__).parent / "data" / "scanned.pdf"
ROOT = Path(__file__).parent.parent


def run(ndi: FakeNdi, mode: str = "low") -> str:
    return parse_text(SCAN, ".pdf", api_key=NACE_KEY, parse_mode=mode, client=ndi.client())


def test_returns_the_text_and_deletes_the_job_and_the_file() -> None:
    ndi = FakeNdi()
    text = run(ndi, "medium")
    assert text == recorded("scanned-pdf")["result"]["document"]["text"]
    assert ndi.routes() == ["grant", "upload", "parse", "job_delete", "file_delete"]
    body = ndi.body("parse")
    assert body["parse_mode"] == "medium"
    assert body["output"] == {"formats": ["text"], "include_page_markers": False}
    assert body["source"]["file_id"] == FILE_ID


def test_every_nace_request_names_this_package_and_its_version() -> None:
    name = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["name"]
    expected = f"{name}/{version(name)}"
    ndi = FakeNdi()
    run(ndi)
    nace = [r for r in ndi.requests if r.url.host == "ndi.test"]
    assert nace
    for request in nace:
        assert request.headers["X-Nace-Client"] == expected
        assert request.headers["User-Agent"].endswith(f" {expected}")


def test_waits_for_a_job_still_running_after_the_create_wait() -> None:
    ndi = FakeNdi()
    ndi.queue("parse", (202, with_status(ndi.job, "running", result=None)))
    assert "Harbor Lane Plumbing" in run(ndi)
    assert ndi.routes().count("job") == 1


def test_a_failed_job_raises_and_is_still_cleaned_up() -> None:
    ndi = FakeNdi()
    failed = with_status(ndi.job, "failed", result=None, error={"message": "bad scan"})
    ndi.queue("parse", (200, failed))
    with pytest.raises(NaceJobFailedError):
        run(ndi)
    assert ndi.routes()[-2:] == ["job_delete", "file_delete"]


def test_a_cut_off_result_reads_the_full_content_link() -> None:
    ndi = FakeNdi(files={"document-content": "# full text\n\nall of it"})
    job = with_status(ndi.job, "succeeded")
    job["result"]["document"]["content_url"] = (
        f"https://ndi.test/v1/documents/jobs/{job['job_id']}/document-content/abc"
    )
    ndi.job = job
    assert run(ndi) == "# full text\n\nall of it"
    assert "job_file" in ndi.routes()


def test_a_failed_job_delete_still_deletes_the_file() -> None:
    ndi = FakeNdi()
    ndi.queue("job_delete", (500, {"error": {"type": "api_error", "message": "boom"}}))
    assert run(ndi)
    assert ndi.routes()[-1] == "file_delete"


def test_saves_the_converted_pdf_of_an_office_file(tmp_path: Path) -> None:
    ndi = FakeNdi(files={"converted-pdf": b"%PDF-1.7 converted"})
    job = with_status(ndi.job, "succeeded")
    job["result"]["converted_pdf_url"] = (
        f"https://ndi.test/v1/documents/jobs/{job['job_id']}/converted-pdf/ref"
    )
    ndi.job = job
    target = tmp_path / "archive.pdf"
    parse_text(
        SCAN, ".docx", api_key=NACE_KEY, parse_mode="low", pdf_to=target, client=ndi.client()
    )
    assert target.read_bytes() == b"%PDF-1.7 converted"
    signed = [r for r in ndi.requests if r.url.host == "storage.ndi.test"]
    assert signed and "authorization" not in signed[0].headers
    assert ndi.routes()[-2:] == ["job_delete", "file_delete"]


def test_no_converted_pdf_is_an_error_and_still_cleans_up(tmp_path: Path) -> None:
    ndi = FakeNdi()
    with pytest.raises(NaceError, match="no converted PDF"):
        parse_text(
            SCAN,
            ".docx",
            api_key=NACE_KEY,
            parse_mode="low",
            pdf_to=tmp_path / "a.pdf",
            client=ndi.client(),
        )
    assert ndi.routes()[-2:] == ["job_delete", "file_delete"]


def test_tables_become_tab_separated_rows() -> None:
    markdown = (
        "## Q1 Sales\n\n| Region | EUR |\n|---|:---:|\n| North \\| East | 120 |\n| West | 98 |"
    )
    assert table_text(markdown) == "Q1 Sales\n\nRegion\tEUR\nNorth | East\t120\nWest\t98"


def spreadsheet_job(ndi: FakeNdi, sheets: list[dict], markdown: str) -> None:
    job = with_status(ndi.job, "succeeded")
    job["result"]["lane"] = "spreadsheet"
    job["result"]["document"].update(text=None, markdown=markdown, spreadsheet={"sheets": sheets})
    ndi.job = job


def test_a_spreadsheet_is_read_as_markdown_tables(tmp_path: Path) -> None:
    ndi = FakeNdi()
    spreadsheet_job(
        ndi,
        [{"sheet_name": "Invoice", "content_url": None}],
        "## Invoice\n\n| Item | EUR |\n|---|---|\n| Labour | 120 |",
    )
    text = parse_text(
        SCAN, ".xlsx", api_key=NACE_KEY, parse_mode="low", spreadsheet=True, client=ndi.client()
    )
    assert text == "Invoice\n\nItem\tEUR\nLabour\t120"
    assert ndi.body("parse")["output"] == {
        "formats": ["markdown"],
        "table_format": "markdown",
        "include_page_markers": False,
    }


def test_a_large_spreadsheet_reads_each_sheet_link(tmp_path: Path) -> None:
    ndi = FakeNdi(files={"spreadsheet-content": "| a | b |\n|---|---|\n| 1 | 2 |"})
    base = f"https://ndi.test/v1/documents/jobs/{ndi.job['job_id']}/spreadsheet-content"
    sheets = [{"sheet_name": n, "content_url": f"{base}/{n}"} for n in ("one", "two")]
    spreadsheet_job(ndi, sheets, "| preview |")
    text = parse_text(
        SCAN, ".xlsx", api_key=NACE_KEY, parse_mode="low", spreadsheet=True, client=ndi.client()
    )
    assert text == "a\tb\n1\t2\n\na\tb\n1\t2"
    assert ndi.routes().count("job_file") == 2
