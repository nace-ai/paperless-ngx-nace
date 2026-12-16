"""A fake NDI document service: answers by route and records each request.

Cut down from open-webui-nace's `tests/fakes.py`. The parse job is a real response
(`tests/recorded/scanned-pdf.json`).
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from nace_sdk import NaceClient, RetryPolicy

Reply = tuple[int, Any]

RECORDED = Path(__file__).parent / "recorded"
NACE_KEY = "nace_sk_FAKE_FOR_TEST"
WS_ID = "2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e"
FILE_ID = "3c4d5e6f-7a8b-4c9d-0e1f-2a3b4c5d6e7f"
UPLOAD_URL = "https://upload.ndi.test/uploads"
SIGNED_URL = "https://storage.ndi.test/converted.pdf?sig=x"


def recorded(name: str) -> dict[str, Any]:
    job = json.loads((RECORDED / f"{name}.json").read_text())
    job.pop("_note", None)
    return job


def with_status(job: dict[str, Any], status: str, **changes: Any) -> dict[str, Any]:
    job = copy.deepcopy(job)
    job.update(status=status, **changes)
    return job


@dataclass
class FakeNdi:
    job: dict[str, Any] = field(default_factory=lambda: recorded("scanned-pdf"))
    files: dict[str, str | bytes] = field(default_factory=dict)
    """Job file bodies by kind: `document-content` (text), `converted-pdf` (bytes, signed link)."""
    replies: dict[str, list[Reply]] = field(default_factory=dict)
    requests: list[httpx.Request] = field(default_factory=list)

    def client(self) -> NaceClient:
        from paperless_ngx_nace.ndi import CLIENT_NAME

        return NaceClient(
            api_key=NACE_KEY,
            base_url="https://ndi.test",
            client_info=CLIENT_NAME,
            transport=httpx.MockTransport(self),
            retry=RetryPolicy(max_retries=0),
        )

    def queue(self, route: str, *replies: Reply) -> None:
        self.replies.setdefault(route, []).extend(replies)

    def routes(self) -> list[str]:
        return [self._route(r) for r in self.requests]

    def body(self, route: str) -> dict[str, Any]:
        return json.loads(next(r for r in self.requests if self._route(r) == route).content)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        route = self._route(request)
        queued = self.replies.get(route)
        status, payload = queued.pop(0) if queued else self._default(route, request)
        headers = {"x-request-id": "req_test"}
        if payload is None:
            return httpx.Response(status, headers=headers)
        if isinstance(payload, bytes):
            headers["content-type"] = "application/pdf"
            return httpx.Response(status, content=payload, headers=headers)
        if isinstance(payload, str):
            headers["content-type"] = "text/markdown; charset=utf-8"
            return httpx.Response(status, text=payload, headers=headers)
        return httpx.Response(status, json=payload, headers=headers)

    @staticmethod
    def _route(request: httpx.Request) -> str:
        method, parts = request.method, [p for p in request.url.path.split("/") if p]
        if request.url.host == "storage.ndi.test":
            return "storage"
        if parts == ["uploads"]:
            return "upload"
        if parts == ["v1", "documents", "upload-grants"]:
            return "grant"
        if parts == ["v1", "documents", "parse"]:
            return "parse"
        if parts[:3] == ["v1", "documents", "jobs"]:
            if len(parts) == 4:
                return "job_delete" if method == "DELETE" else "job"
            return "job_file"
        if method == "DELETE" and parts[:3] == ["v1", "documents", "workspaces"]:
            return "file_delete"
        return "unknown"

    def _default(self, route: str, request: httpx.Request) -> Reply:
        if route == "grant":
            return 200, {
                "workspace_id": WS_ID,
                "upload_url": UPLOAD_URL,
                "token": "upl_FAKE_FOR_TEST",
                "expires_at": "2026-12-15T12:00:00Z",
            }
        if route == "upload":
            return 200, {
                "job_id": "upload-job",
                "kind": "file_upload",
                "status": "succeeded",
                "result": {"file": {"workspace_id": WS_ID, "file_id": FILE_ID, "path": "x"}},
            }
        if route in ("parse", "job"):
            return 200, self.job
        if route == "job_delete":
            return 204, None
        if route == "file_delete":
            return 200, {
                "object": "file_deletion",
                "workspace_id": WS_ID,
                "file_id": FILE_ID,
                "status": "deleted",
            }
        if route == "job_file":
            kind = request.url.path.split("/")[5]
            if kind == "converted-pdf":
                # A stored file: the job route answers with a signed link (`redirect=false`).
                return 200, {"url": SIGNED_URL, "expires_at": 4102444800}
            return 200, self.files.get(kind, "")
        if route == "storage":
            return 200, self.files["converted-pdf"]
        return 404, {"error": {"type": "not_found", "message": f"no fake route {route}"}}
