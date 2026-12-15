"""`parse_text` against the fake NDI service."""

from __future__ import annotations

import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest
from nace_sdk import NaceJobFailedError

from paperless_ngx_nace.ndi import parse_text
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
    ndi = FakeNdi(content="# full text\n\nall of it")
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
