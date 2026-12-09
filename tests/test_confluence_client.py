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
"""Checks the shared Confluence client: URLs, login, error messages, space lookup."""

import httpx2
import pytest
from soar_sdk.exceptions import ActionFailure

from src import confluence_client
from src.confluence_client import build_url, confluence_request, resolve_space_id

from .conftest import (
    BASE_URL,
    DUPLICATE_TITLE,
    FAKE_TOKEN,
    FAKE_USERNAME,
    NOT_FOUND,
    SPACE,
    UNAUTHORIZED,
    make_asset,
)


@pytest.mark.parametrize(
    "base_url, base_path, expected",
    [
        (BASE_URL, "/wiki/api/v2", f"{BASE_URL}/wiki/api/v2/spaces"),
        (BASE_URL + "/", "wiki/api/v2/", f"{BASE_URL}/wiki/api/v2/spaces"),
        (BASE_URL, "//wiki/api/v2//", f"{BASE_URL}/wiki/api/v2/spaces"),
        # Empty or missing Base Path: Base URL + endpoint, as legacy
        (BASE_URL, "", f"{BASE_URL}/spaces"),
        (BASE_URL, None, f"{BASE_URL}/spaces"),
        # The whole API path in Base URL also works, as legacy
        (f"{BASE_URL}/wiki/api/v2/", "", f"{BASE_URL}/wiki/api/v2/spaces"),
        # ...and is not doubled if that asset later gets the Base Path default
        (f"{BASE_URL}/wiki/api/v2", "/wiki/api/v2", f"{BASE_URL}/wiki/api/v2/spaces"),
    ],
)
def test_build_url_joins_like_legacy(base_url, base_path, expected) -> None:
    asset = make_asset(base_url=base_url, base_path=base_path)

    assert build_url(asset, "/spaces") == expected


def test_request_sends_basic_auth_accept_header_and_timeout(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 200, {"results": []})

    confluence_request(asset, "GET", "spaces", params={"limit": 1})

    call = confluence.calls[0]
    assert call.kwargs["auth"] == (FAKE_USERNAME, FAKE_TOKEN)
    assert call.kwargs["headers"] == {"Accept": "application/json"}
    assert call.kwargs["timeout"] == 30
    assert call.kwargs["follow_redirects"] is True
    assert call.params == {"limit": 1}


def _real_httpx2_with(monkeypatch, handler) -> list:
    """Send requests through real httpx2 (redirect handling included) to a fake transport."""
    seen = []

    def recording_handler(request):
        seen.append(request)
        return handler(request)

    def request(method, url, *, verify=True, **kwargs):
        transport = httpx2.MockTransport(recording_handler)
        with httpx2.Client(transport=transport, verify=verify) as client:
            return client.request(method, url, **kwargs)

    monkeypatch.setattr(confluence_client.httpx2, "request", request)
    return seen


def test_http_base_url_follows_the_https_redirect_with_login(monkeypatch) -> None:
    # Legacy (requests) followed this redirect, so an http:// Base URL kept working
    def handler(request):
        if request.url.scheme == "http":
            return httpx2.Response(
                301, headers={"Location": str(request.url.copy_with(scheme="https"))}
            )
        return httpx2.Response(200, json={"results": [SPACE]})

    seen = _real_httpx2_with(monkeypatch, handler)
    asset = make_asset(base_url="http://example.atlassian.net")

    assert confluence_request(asset, "GET", "spaces") == {"results": [SPACE]}
    assert [r.url.scheme for r in seen] == ["http", "https"]
    assert "authorization" in seen[1].headers


def test_redirect_to_another_host_does_not_send_the_login(monkeypatch) -> None:
    def handler(request):
        if request.url.host == "example.atlassian.net":
            return httpx2.Response(
                302, headers={"Location": "https://login.example.com/"}
            )
        return httpx2.Response(200, text="<html>login page</html>")

    seen = _real_httpx2_with(monkeypatch, handler)

    with pytest.raises(ActionFailure, match="Unable to parse JSON response"):
        confluence_request(make_asset(), "GET", "spaces")

    assert seen[1].url.host == "login.example.com"
    assert "authorization" not in seen[1].headers


@pytest.mark.parametrize(
    "setting, expected", [(True, True), (None, True), (False, False)]
)
def test_request_verifies_certificate_unless_turned_off(
    confluence, setting, expected
) -> None:
    confluence.reply("GET", "spaces", 200, {"results": []})

    confluence_request(make_asset(verify_server_cert=setting), "GET", "spaces")

    assert confluence.calls[0].kwargs["verify"] is expected


def test_request_returns_parsed_json(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 200, {"results": [SPACE]})

    assert confluence_request(asset, "GET", "spaces") == {"results": [SPACE]}


def test_empty_success_reply_is_an_empty_dict(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 204, None)

    assert confluence_request(asset, "GET", "spaces") == {}


def test_v2_error_reply_shows_status_and_title(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 404, NOT_FOUND)

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "GET", "spaces")

    assert error.value.message == "Error from server. Status code: 404. Not Found"


def test_v2_error_reply_includes_detail(confluence, asset) -> None:
    confluence.reply("POST", "pages", 400, DUPLICATE_TITLE)

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "POST", "pages", json_body={})

    assert error.value.message == (
        "Error from server. Status code: 400. A page with this title already exists: "
        "A page already exists with the same TITLE in this space"
    )


def test_message_style_error_reply(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 401, UNAUTHORIZED)

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "GET", "spaces")

    assert error.value.message == (
        "Error from server. Status code: 401. Unauthorized; scope does not match"
    )


def test_html_error_reply_is_shown_as_short_text(confluence, asset) -> None:
    page = "<html><body><h1>503 Service Unavailable</h1>" + "x" * 900 + "</body></html>"
    confluence.reply("GET", "spaces", 503, page)

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "GET", "spaces")

    message = error.value.message
    assert message.startswith(
        "Error from server. Status code: 503. 503 Service Unavailable"
    )
    assert "<h1>" not in message
    assert message.endswith("...")


def test_redirect_is_an_error_that_points_at_the_url(confluence, asset) -> None:
    confluence.reply_with(
        "GET",
        "spaces",
        lambda call: (302, None, {"Location": "https://example.atlassian.net/login"}),
    )

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "GET", "spaces")

    assert "Status code: 302" in error.value.message
    assert "redirected the request to https://example.atlassian.net/login" in (
        error.value.message
    )


def test_success_reply_that_is_not_json_fails(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 200, "<html>login page</html>")

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "GET", "spaces")

    assert error.value.message == "Unable to parse JSON response. Status code: 200"


def test_connection_error_becomes_action_failure(monkeypatch, asset) -> None:
    def refuse(method, url, **kwargs):
        raise httpx2.ConnectError("Connection refused")

    monkeypatch.setattr(confluence_client.httpx2, "request", refuse)

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "GET", "spaces")

    assert error.value.message == "Connection error: Connection refused"


def test_error_messages_never_include_the_token(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 401, UNAUTHORIZED)

    with pytest.raises(ActionFailure) as error:
        confluence_request(asset, "GET", "spaces")

    assert FAKE_TOKEN not in str(error.value)


def test_resolve_space_id_looks_up_the_key(confluence, asset) -> None:
    confluence.add_space()

    assert resolve_space_id(asset, "TST") == "98307"
    assert confluence.calls[0].params == {"keys": "TST", "limit": 1}


def test_resolve_space_id_ignores_surrounding_spaces(confluence, asset) -> None:
    confluence.add_space()

    assert resolve_space_id(asset, "  TST ") == "98307"


def test_resolve_space_id_accepts_a_numeric_space_id(confluence, asset) -> None:
    # 3.0.x sent the parameter as the space ID, so playbooks may pass the number
    confluence.add_space()

    assert resolve_space_id(asset, "98307") == "98307"
    assert [c.path for c in confluence.calls] == [
        "/wiki/api/v2/spaces",
        "/wiki/api/v2/spaces/98307",
    ]


def test_resolve_space_id_fails_for_an_unknown_key(confluence, asset) -> None:
    confluence.add_space()

    with pytest.raises(ActionFailure) as error:
        resolve_space_id(asset, "NOPE")

    assert error.value.message.startswith("Space not found: NOPE.")


def test_resolve_space_id_fails_for_an_unknown_number(confluence, asset) -> None:
    confluence.add_space()

    with pytest.raises(ActionFailure) as error:
        resolve_space_id(asset, "12345")

    assert error.value.message.startswith("Space not found: 12345.")


def test_resolve_space_id_needs_a_key(confluence, asset) -> None:
    with pytest.raises(ActionFailure) as error:
        resolve_space_id(asset, "   ")

    assert error.value.message == "Space key is required"
    assert confluence.calls == []


def test_resolve_space_id_passes_on_server_errors(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 401, UNAUTHORIZED)

    with pytest.raises(ActionFailure) as error:
        resolve_space_id(asset, "TST")

    assert "Status code: 401" in error.value.message


def test_numeric_id_lookup_reports_outages_as_they_are(confluence, asset) -> None:
    # Only "no such space" (400/404) becomes "Space not found"
    confluence.add_space()
    confluence.reply("GET", "spaces/12345", 503, "<html>Service Unavailable</html>")

    with pytest.raises(ActionFailure) as error:
        resolve_space_id(asset, "12345")

    assert error.value.message.startswith("Error from server. Status code: 503.")


def test_http_errors_keep_the_status_code(confluence, asset) -> None:
    confluence.reply("GET", "spaces", 429, {"message": "Rate limit exceeded"})

    with pytest.raises(confluence_client.ConfluenceHTTPError) as error:
        confluence_request(asset, "GET", "spaces")

    assert error.value.status_code == 429
