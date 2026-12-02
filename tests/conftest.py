# Copyright (c) 2026 Splunk Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Shared helpers for the Confluence unit tests.

None of these tests call Confluence. The `confluence` fixture replaces the HTTP
call with a fake server that answers from prepared replies, so the real client
code (URL building, login, query parameters, error parsing) still runs.

Sample replies follow the Confluence Cloud REST API v2 reference:
https://developer.atlassian.com/cloud/confluence/rest/v2/
"""

import copy
from collections.abc import Callable
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit

import httpx2
import pytest

from src import confluence_client

# Not real credentials. Tests use them to check where they are (and are not) sent.
FAKE_USERNAME = "soar-test@example.com"
FAKE_TOKEN = "fake-test-token"

BASE_URL = "https://example.atlassian.net"
API_PATH = "/wiki/api/v2"
WIKI_BASE = f"{BASE_URL}/wiki"

SPACE = {
    "id": "98307",
    "key": "TST",
    "name": "Test space",
    "type": "global",
    "status": "current",
    "homepageId": "65601",
    "_links": {"webui": "/spaces/TST", "base": WIKI_BASE},
}

VERSION = {
    "createdAt": "2026-12-01T09:05:07.271Z",
    "message": "",
    "number": 1,
    "minorEdit": False,
    "authorId": "712020:0a1b2c3d",
}

# Reply to POST /pages
CREATED_PAGE = {
    "id": "1703942",
    "status": "current",
    "title": "Shift Log",
    "spaceId": "98307",
    "parentId": "65601",
    "parentType": "page",
    "position": 1,
    "authorId": "712020:0a1b2c3d",
    "ownerId": "712020:0a1b2c3d",
    "lastOwnerId": None,
    "createdAt": "2026-12-01T09:05:07.271Z",
    "version": VERSION,
    "body": {},
    "_links": {
        "editui": "/pages/resumedraft.action?draftId=1703942",
        "webui": "/spaces/TST/pages/1703942/Shift+Log",
        "edituiv2": "/spaces/TST/pages/edit-v2/1703942",
        "tinyui": "/x/BgAa",
        "base": WIKI_BASE,
    },
}

# Reply to GET /pages?space-id=...&title=...&body-format=storage
PAGE_LIST = {
    "results": [
        {
            "id": "65601",
            "status": "current",
            "title": "Shift Log 2",
            "spaceId": "98307",
            "parentId": "65600",
            "parentType": "page",
            "position": 3,
            "authorId": "712020:0a1b2c3d",
            "ownerId": "712020:0a1b2c3d",
            "lastOwnerId": None,
            "createdAt": "2026-11-30T10:00:00.000Z",
            "version": VERSION,
            "body": {
                "storage": {"representation": "storage", "value": "<p>Shift notes</p>"}
            },
            "_links": {
                "editui": "/pages/resumedraft.action?draftId=65601",
                "webui": "/spaces/TST/pages/65601/Shift+Log+2",
                "tinyui": "/x/QQAB",
            },
        }
    ],
    "_links": {"base": WIKI_BASE},
}

# Reply to POST /footer-comments
CREATED_COMMENT = {
    "id": "1703967",
    "status": "current",
    "title": "Re: Shift Log",
    "pageId": "1703942",
    "version": VERSION,
    "body": {"storage": {"representation": "storage", "value": "test comment"}},
    "_links": {
        "webui": "/spaces/TST/pages/1703942/Shift+Log?focusedCommentId=1703967",
        "base": WIKI_BASE,
    },
}

# Error replies in the v2 shape
NOT_FOUND = {
    "errors": [
        {"status": 404, "code": "NOT_FOUND", "title": "Not Found", "detail": None}
    ]
}
DUPLICATE_TITLE = {
    "errors": [
        {
            "status": 400,
            "code": "INVALID_REQUEST_PARAMETER",
            "title": "A page with this title already exists",
            "detail": "A page already exists with the same TITLE in this space",
        }
    ]
}
UNAUTHORIZED = {"code": 401, "message": "Unauthorized; scope does not match"}


@dataclass
class Call:
    method: str
    url: str
    kwargs: dict[str, Any]

    @property
    def path(self) -> str:
        return urlsplit(self.url).path

    @property
    def params(self) -> dict[str, Any]:
        return self.kwargs.get("params") or {}

    @property
    def json(self) -> Any:
        return self.kwargs.get("json")


# (status, body) or (status, body, headers), or a function of the call returning one
Reply = tuple | Callable[[Call], tuple]


@dataclass
class FakeConfluence:
    """A fake Confluence server: replies by (method, path) and records each call."""

    routes: dict[tuple[str, str], Reply] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)

    def reply(self, method: str, endpoint: str, status: int, body: Any = None) -> None:
        self.routes[(method, f"{API_PATH}/{endpoint}")] = (status, copy.deepcopy(body))

    def reply_with(self, method: str, endpoint: str, handler: Callable) -> None:
        self.routes[(method, f"{API_PATH}/{endpoint}")] = handler

    def add_space(self, space: dict[str, Any] = SPACE) -> None:
        """Answer the space lookup by key and by ID for this space only."""

        def by_key(call: Call) -> tuple[int, Any]:
            found = [space] if call.params.get("keys") == space["key"] else []
            return 200, {"results": found, "_links": {"base": WIKI_BASE}}

        self.reply_with("GET", "spaces", by_key)
        self.reply("GET", f"spaces/{space['id']}", 200, space)

    def __call__(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        call = Call(method, url, kwargs)
        self.calls.append(call)
        route = self.routes.get((method, call.path), (404, NOT_FOUND))
        status, body, *rest = route(call) if callable(route) else route
        headers = rest[0] if rest else None
        request = httpx2.Request(method, url)
        if isinstance(body, str):
            return httpx2.Response(status, text=body, headers=headers, request=request)
        if body is None:
            return httpx2.Response(status, headers=headers, request=request)
        return httpx2.Response(
            status, json=copy.deepcopy(body), headers=headers, request=request
        )

    def calls_to(self, method: str, endpoint: str) -> list[Call]:
        return [
            c
            for c in self.calls
            if c.method == method and c.path == f"{API_PATH}/{endpoint}"
        ]


@pytest.fixture
def confluence(monkeypatch) -> FakeConfluence:
    fake = FakeConfluence()
    monkeypatch.setattr(confluence_client.httpx2, "request", fake)
    return fake


class FakeSoar:
    """Stands in for the SOAR client. Only records the summary an action sets."""

    def __init__(self) -> None:
        self.summary = None

    def set_summary(self, summary: Any) -> None:
        self.summary = summary


@pytest.fixture
def soar() -> FakeSoar:
    return FakeSoar()


def make_asset(**overrides: Any) -> SimpleNamespace:
    """An asset like a configured Confluence Cloud asset. Actions only read these."""
    values = {
        "base_url": BASE_URL,
        "base_path": API_PATH,
        "username": FAKE_USERNAME,
        "apitoken": FAKE_TOKEN,
        "verify_server_cert": True,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.fixture
def asset() -> SimpleNamespace:
    return make_asset()
