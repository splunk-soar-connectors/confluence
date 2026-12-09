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
"""Checks the make request action against a fake Confluence server."""

import json
from typing import Any

import httpx2
import pytest
from soar_sdk.exceptions import ActionFailure

from src import confluence_client
from src.actions.make_request import (
    ConfluenceMakeRequestParams,
    make_request,
    make_request_action,
)

from .conftest import (
    API_PATH,
    BASE_URL,
    FAKE_TOKEN,
    FAKE_USERNAME,
    NOT_FOUND,
    SPACE,
    make_asset,
)


def _params(**overrides: Any) -> ConfluenceMakeRequestParams:
    # None means "left blank", which reaches the action as a missing field
    values = {"http_method": "GET", "endpoint": "/spaces", **overrides}
    return ConfluenceMakeRequestParams(
        **{name: value for name, value in values.items() if value is not None}
    )


def test_get_with_only_required_fields(confluence, soar, asset) -> None:
    confluence.reply("GET", "spaces", 200, {"results": [SPACE]})

    output = make_request(_params(), soar, asset)

    assert output.status_code == 200
    assert json.loads(output.response_body) == {"results": [SPACE]}
    [call] = confluence.calls
    assert call.method == "GET"
    assert call.url == f"{BASE_URL}{API_PATH}/spaces"
    # The same login, timeout, redirect and TLS handling as every other action
    assert call.kwargs["auth"] == (FAKE_USERNAME, FAKE_TOKEN)
    assert call.kwargs["headers"] == {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    assert call.kwargs["timeout"] == 30
    assert call.kwargs["follow_redirects"] is True
    assert call.kwargs["verify"] is True
    assert call.kwargs["params"] is None
    assert call.kwargs["json"] is None
    assert "content" not in call.kwargs


def test_endpoint_without_leading_slash_is_fixed(confluence, soar, asset) -> None:
    confluence.reply("GET", "pages/12345", 200, {"id": "12345"})

    make_request(_params(endpoint="pages/12345"), soar, asset)

    assert confluence.calls[0].path == f"{API_PATH}/pages/12345"


@pytest.mark.parametrize(
    "endpoint",
    [
        # v1 API, which has no v2 equivalent (CQL search)
        "/wiki/rest/api/search?cql=type=page",
        # A v2 _links.next value, which already includes the API path
        "/wiki/api/v2/pages?cursor=abc",
    ],
)
def test_wiki_paths_go_to_the_site_without_the_base_path(
    confluence, soar, asset, endpoint
) -> None:
    make_request(_params(endpoint=endpoint), soar, asset)

    assert confluence.calls[0].url == f"{BASE_URL}{endpoint}"


def test_wiki_paths_use_only_the_host_of_an_older_base_url(confluence, soar) -> None:
    # An older asset with the whole API path in Base URL
    asset = make_asset(base_url=f"{BASE_URL}/wiki/api/v2", base_path="")

    make_request(_params(endpoint="/wiki/rest/api/space"), soar, asset)

    assert confluence.calls[0].url == f"{BASE_URL}/wiki/rest/api/space"


def test_wiki_paths_need_a_full_base_url(confluence, soar) -> None:
    asset = make_asset(base_url="example.atlassian.net")

    with pytest.raises(ActionFailure, match="Invalid Base URL"):
        make_request(_params(endpoint="/wiki/rest/api/space"), soar, asset)

    assert confluence.calls == []


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://evil.example/x",
        "http://evil.example/x",
        "HTTPS://evil.example/x",
        "ftp://evil.example/x",
        "//evil.example/x",
        "/spaces#top",
        "/spaces\r\nX-Injected: 1",
        "/spa\tces",
        "/spaces\x7f",
        "",
        "   ",
    ],
)
def test_full_urls_and_empty_endpoints_are_rejected(
    confluence, soar, asset, endpoint
) -> None:
    # Only paths on the asset's site are allowed, so the login never goes elsewhere
    with pytest.raises(ActionFailure, match="Invalid endpoint"):
        make_request(_params(endpoint=endpoint), soar, asset)

    assert confluence.calls == []


@pytest.mark.parametrize("status", [400, 401, 404, 500])
def test_error_status_is_returned_not_raised(confluence, soar, asset, status) -> None:
    confluence.reply("GET", "pages/1", status, NOT_FOUND)

    output = make_request(_params(endpoint="/pages/1"), soar, asset)

    assert output.status_code == status
    assert json.loads(output.response_body) == NOT_FOUND


def test_empty_reply_gives_an_empty_body(confluence, soar, asset) -> None:
    confluence.reply("DELETE", "pages/1", 204)

    output = make_request(
        _params(http_method="DELETE", endpoint="/pages/1"), soar, asset
    )

    assert output.status_code == 204
    assert output.response_body == ""


def test_invalid_url_fails_the_action_cleanly(monkeypatch, soar, asset) -> None:
    # httpx2.InvalidURL is not an HTTPError; it must not become a traceback
    def invalid(*args: Any, **kwargs: Any) -> None:
        raise httpx2.InvalidURL("Invalid port: 'x'")

    monkeypatch.setattr(confluence_client.httpx2, "request", invalid)

    with pytest.raises(ActionFailure, match="Invalid request URL: Invalid port"):
        make_request(_params(), soar, asset)


def test_connection_error_fails_the_action(monkeypatch, soar, asset) -> None:
    def refuse(*args: Any, **kwargs: Any) -> None:
        raise httpx2.ConnectError("Connection refused")

    monkeypatch.setattr(confluence_client.httpx2, "request", refuse)

    with pytest.raises(ActionFailure, match="Connection error: Connection refused"):
        make_request(_params(), soar, asset)


def test_custom_headers_are_merged_with_defaults(confluence, soar, asset) -> None:
    make_request(_params(headers='{"accept": "text/html", "X-Test": 1}'), soar, asset)

    assert confluence.calls[0].kwargs["headers"] == {
        "Content-Type": "application/json",
        "accept": "text/html",
        "X-Test": "1",
    }


@pytest.mark.parametrize("headers", ["not-json", '["a"]', '"Accept"'])
def test_invalid_headers_are_rejected(confluence, soar, asset, headers) -> None:
    with pytest.raises(ActionFailure, match="Invalid JSON headers"):
        make_request(_params(headers=headers), soar, asset)

    assert confluence.calls == []


@pytest.mark.parametrize(
    "headers", ['{"X-A": null}', '{"X-A": {"b": 1}}', '{"X-A": ["b"]}']
)
def test_nested_header_values_are_rejected(confluence, soar, asset, headers) -> None:
    with pytest.raises(ActionFailure, match="values must be strings"):
        make_request(_params(headers=headers), soar, asset)

    assert confluence.calls == []


def test_header_true_and_numbers_are_sent_as_json_text(confluence, soar, asset) -> None:
    make_request(_params(headers='{"X-Flag": true, "X-N": 1.5}'), soar, asset)

    headers = confluence.calls[0].kwargs["headers"]
    assert headers["X-Flag"] == "true"
    assert headers["X-N"] == "1.5"


@pytest.mark.parametrize("headers", ['{"X-A": "1\\r\\nX-B: 2"}', '{"X\\nA": "1"}'])
def test_header_control_characters_are_rejected(
    confluence, soar, asset, headers
) -> None:
    with pytest.raises(ActionFailure, match="control characters"):
        make_request(_params(headers=headers), soar, asset)

    assert confluence.calls == []


@pytest.mark.parametrize("headers", ['{"X-A": "\\u00e9"}', '{"X-\\u00e9": "1"}'])
def test_non_ascii_headers_are_rejected(confluence, soar, asset, headers) -> None:
    # httpx2 can only send ASCII headers and fails with an unhandled error
    with pytest.raises(ActionFailure, match="only ASCII"):
        make_request(_params(headers=headers), soar, asset)

    assert confluence.calls == []


def test_nan_header_values_are_rejected(confluence, soar, asset) -> None:
    with pytest.raises(ActionFailure, match="Invalid JSON headers"):
        make_request(_params(headers='{"X-A": NaN}'), soar, asset)

    assert confluence.calls == []


@pytest.mark.parametrize(
    "name", ["Authorization", "authorization", "Proxy-Authorization", "Cookie", "Host"]
)
def test_login_and_host_headers_cannot_be_overridden(
    confluence, soar, asset, name
) -> None:
    with pytest.raises(ActionFailure, match="can't be set"):
        make_request(_params(headers=json.dumps({name: "x"})), soar, asset)

    assert confluence.calls == []


def test_json_query_parameters_are_passed_as_params(confluence, soar, asset) -> None:
    make_request(_params(query_parameters='{"keys": "TST", "limit": 5}'), soar, asset)

    call = confluence.calls[0]
    assert call.path == f"{API_PATH}/spaces"
    assert call.kwargs["params"] == [("keys", "TST"), ("limit", 5)]


def test_json_query_parameters_are_merged_with_the_endpoint_query(
    confluence, soar, asset
) -> None:
    make_request(
        _params(endpoint="/pages?title=Log&limit=1", query_parameters='{"limit": 2}'),
        soar,
        asset,
    )

    call = confluence.calls[0]
    assert call.path == f"{API_PATH}/pages"
    assert call.kwargs["params"] == [("title", "Log"), ("limit", 2)]


def test_query_string_is_appended_to_the_endpoint(confluence, soar, asset) -> None:
    make_request(_params(query_parameters="?keys=TST&limit=1"), soar, asset)

    assert confluence.calls[0].url == f"{BASE_URL}{API_PATH}/spaces?keys=TST&limit=1"
    assert confluence.calls[0].kwargs["params"] is None


@pytest.mark.parametrize("query", ["a=1#frag", "a=1\r\nb=2"])
def test_bad_query_strings_are_rejected(confluence, soar, asset, query) -> None:
    with pytest.raises(ActionFailure, match="Invalid query parameters"):
        make_request(_params(query_parameters=query), soar, asset)

    assert confluence.calls == []


@pytest.mark.parametrize(
    "query",
    [
        '{"a": {"b": 1}}',
        '{"a": null}',
        '{"a": [[1]]}',
        '{"a": [null]}',
        '{"a": NaN}',
        '{"a": [Infinity]}',
    ],
)
def test_nested_query_values_are_rejected(confluence, soar, asset, query) -> None:
    with pytest.raises(ActionFailure, match="values must be strings"):
        make_request(_params(query_parameters=query), soar, asset)

    assert confluence.calls == []


def test_non_object_json_query_parameters_are_rejected(confluence, soar, asset) -> None:
    with pytest.raises(ActionFailure, match="Invalid query parameters"):
        make_request(_params(query_parameters='["keys"]'), soar, asset)


def test_post_sends_the_json_body(confluence, soar, asset) -> None:
    body = {"spaceId": "98307", "status": "current", "title": "Shift Log"}
    confluence.reply("POST", "pages", 200, {"id": "1703942"})

    output = make_request(
        _params(http_method="POST", endpoint="/pages", body=json.dumps(body)),
        soar,
        asset,
    )

    assert output.status_code == 200
    assert confluence.calls[0].json == body
    assert "content" not in confluence.calls[0].kwargs


def test_plain_text_body_is_sent_as_is(confluence, soar, asset) -> None:
    make_request(
        _params(
            http_method="PUT",
            endpoint="/pages/1",
            headers='{"Content-Type": "text/plain"}',
            body="<p>raw</p>",
        ),
        soar,
        asset,
    )

    call = confluence.calls[0]
    assert call.json is None
    assert call.kwargs["content"] == "<p>raw</p>"


@pytest.mark.parametrize("body", ["{not json", '{"a": NaN}', "[Infinity]", "-Infinity"])
def test_invalid_json_body_is_rejected(confluence, soar, asset, body) -> None:
    # Python's json accepts NaN and Infinity, but httpx2 can't send them
    with pytest.raises(ActionFailure, match="Invalid JSON body"):
        make_request(_params(http_method="POST", body=body), soar, asset)

    assert confluence.calls == []


def test_json_null_body_is_sent_as_null(confluence, soar, asset) -> None:
    # httpx2 sends no body for json=None, so an explicit null must go as text
    make_request(_params(http_method="POST", body="null"), soar, asset)

    assert confluence.calls[0].kwargs["content"] == "null"


def test_timeout_is_passed_through(confluence, soar, asset) -> None:
    make_request(_params(timeout=5), soar, asset)

    assert confluence.calls[0].kwargs["timeout"] == 5


@pytest.mark.parametrize("timeout", [0, -1])
def test_timeout_must_be_positive(confluence, soar, asset, timeout) -> None:
    with pytest.raises(ActionFailure, match="timeout must be greater than zero"):
        make_request(_params(timeout=timeout), soar, asset)

    assert confluence.calls == []


@pytest.mark.parametrize(
    "asset_verify, verify_ssl, expected",
    [(True, False, True), (None, False, True), (False, True, False)],
)
def test_tls_check_follows_the_asset_not_verify_ssl(
    confluence, soar, asset_verify, verify_ssl, expected
) -> None:
    # The asset's setting is the approved opt-out; a playbook can't turn it off
    asset = make_asset(verify_server_cert=asset_verify)

    make_request(_params(verify_ssl=verify_ssl), soar, asset)

    assert confluence.calls[0].kwargs["verify"] is expected


@pytest.mark.parametrize(
    "method", ["POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]
)
def test_methods_are_sent_unchanged(confluence, soar, asset, method) -> None:
    make_request(_params(http_method=method), soar, asset)

    assert confluence.calls[0].method == method


def _real_httpx2(monkeypatch, handler) -> list[httpx2.Request]:
    """Send requests through real httpx2 to a fake transport; returns what went out."""
    seen: list[httpx2.Request] = []

    def request(method, url, *, verify=True, **kwargs):
        def record(req):
            seen.append(req)
            return handler(req)

        with httpx2.Client(transport=httpx2.MockTransport(record), verify=verify) as c:
            return c.request(method, url, **kwargs)

    monkeypatch.setattr(confluence_client.httpx2, "request", request)
    return seen


def test_wire_request_has_basic_auth_query_and_json_body(
    monkeypatch, soar, asset
) -> None:
    seen = _real_httpx2(monkeypatch, lambda req: httpx2.Response(200, json={"ok": 1}))

    make_request(
        _params(
            http_method="POST",
            endpoint="/pages?x=1",
            query_parameters='{"y": [1, 2]}',
            body='{"title": "T"}',
        ),
        soar,
        asset,
    )

    [req] = seen
    assert str(req.url) == f"{BASE_URL}{API_PATH}/pages?x=1&y=1&y=2"
    assert req.headers["authorization"].startswith("Basic ")
    assert req.headers["content-type"] == "application/json"
    assert json.loads(req.content) == {"title": "T"}


def test_redirect_to_another_host_drops_the_login(monkeypatch, soar, asset) -> None:
    def handler(req):
        if req.url.host == "example.atlassian.net":
            return httpx2.Response(302, headers={"Location": "https://other.example/x"})
        return httpx2.Response(200, text="elsewhere")

    seen = _real_httpx2(monkeypatch, handler)

    output = make_request(_params(), soar, asset)

    assert output.response_body == "elsewhere"
    assert "authorization" in seen[0].headers
    assert "authorization" not in seen[1].headers


def test_action_result_shows_the_status_code_in_summary_and_message(
    confluence, soar, asset
) -> None:
    # SDK 8.0.2 ignores soar.set_summary() for make request, so the action builds
    # the ActionResult itself; a 404 still completes but is visible in the summary
    result = make_request_action(_params(endpoint="/pages/0"), soar, asset)

    assert result.get_status() is True
    assert result.get_message() == "Status code: 404"
    assert result.get_summary() == {"status_code": 404}
    [row] = result.get_data()
    assert row["status_code"] == 404
    assert json.loads(row["response_body"]) == NOT_FOUND
    assert result.get_param()["endpoint"] == "/pages/0"


def test_failed_action_keeps_its_parameters(confluence, soar, asset) -> None:
    # The SDK's own failure result has no parameters, so the results table
    # would show an empty row
    result = make_request_action(
        _params(endpoint="https://example.com/x", headers='{"X-A": "1"}'),
        soar,
        asset,
    )

    assert result.get_status() is False
    assert "Invalid endpoint" in result.get_message()
    assert result.get_param()["endpoint"] == "https://example.com/x"
    assert result.get_param()["headers"] == '{"X-A": "1"}'
    assert result.get_data() == []
    assert confluence.calls == []
