# Copyright (c) 2019-2026 Splunk Inc.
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
import re
from typing import Any
from urllib.parse import urlsplit

import httpx2
from soar_sdk.exceptions import ActionFailure
from soar_sdk.logging import getLogger

from .asset import Asset
from .consts import DEFAULT_REQUEST_TIMEOUT, MAX_ERROR_TEXT_LENGTH, SPACES_ENDPOINT

logger = getLogger()


class ConfluenceHTTPError(ActionFailure):
    """An error reply from Confluence; keeps the HTTP status code for callers."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


def build_url(asset: Asset, endpoint: str) -> str:
    """Join Base URL, Base Path and the endpoint the same way legacy did.

    Extra slashes are ignored, and an empty Base Path means Base URL + endpoint.
    If Base URL already ends with Base Path (an older asset that put the whole
    API path in Base URL and later got the Base Path default), it is not added
    twice.
    """
    base_url = asset.base_url.rstrip("/")
    base_path = (asset.base_path or "").strip("/")
    if base_path and not base_url.endswith(f"/{base_path}"):
        prefix = f"{base_url}/{base_path}"
    else:
        prefix = base_url
    return f"{prefix}/{endpoint.lstrip('/')}"


def build_site_url(asset: Asset, endpoint: str) -> str:
    """Join the endpoint to the site address only (Base URL's scheme and host).

    Used by make request for full paths such as /wiki/rest/api/search, which
    must not get the Base Path. The host always comes from the asset.
    """
    parts = urlsplit(asset.base_url.strip())
    if not parts.scheme or not parts.netloc:
        raise ActionFailure(
            f"Invalid Base URL: {asset.base_url}. Use the site address, for example "
            "https://example.atlassian.net"
        )
    return f"{parts.scheme}://{parts.netloc}/{endpoint.lstrip('/')}"


def send_request(
    asset: Asset,
    method: str,
    endpoint: str,
    *,
    params: Any = None,
    json_body: Any = None,
    content: str | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = DEFAULT_REQUEST_TIMEOUT,
    from_site_root: bool = False,
) -> httpx2.Response:
    """Send one request to the Confluence REST API and return the raw reply.

    This is the only place that adds the credentials (HTTP basic auth with the
    asset's username and API token), so every action authenticates the same way.
    Connection errors become ActionFailure; HTTP error statuses are returned.
    With from_site_root, the endpoint is joined to the site address without the
    Base Path (see build_site_url).
    """
    method = method.upper()
    if from_site_root:
        url = build_site_url(asset, endpoint)
    else:
        url = build_url(asset, endpoint)
    logger.progress(f"Making {method} request to URL: {url}")

    options: dict[str, Any] = {}
    # Only pass a text body when there is one, so httpx2 can send json_body
    if content is not None:
        options["content"] = content

    try:
        response = httpx2.request(
            method,
            url,
            auth=(asset.username, asset.apitoken),
            headers=headers or {"Accept": "application/json"},
            params=params,
            json=json_body,
            timeout=timeout,
            # Follow redirects as legacy (requests) did, e.g. http:// to https://.
            # httpx2 drops the login on a redirect to another host, as requests does
            follow_redirects=True,
            # Verify unless the asset explicitly turns it off, as legacy did
            verify=asset.verify_server_cert is not False,
            **options,
        )
    except httpx2.HTTPError as e:
        raise ActionFailure(f"Connection error: {e}") from e
    except httpx2.InvalidURL as e:
        # Not an HTTPError: a URL httpx2 can't build, e.g. a bad Base URL
        raise ActionFailure(f"Invalid request URL: {e}") from e

    logger.progress(f"Response Status Code: {response.status_code}")
    return response


def confluence_request(
    asset: Asset,
    method: str,
    endpoint: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: Any = None,
) -> Any:
    """Send one request to the Confluence REST API and return the parsed JSON.

    Connection errors and HTTP error statuses become ActionFailure.
    """
    response = send_request(asset, method, endpoint, params=params, json_body=json_body)
    return _parse_response(response)


def _parse_response(response: httpx2.Response) -> Any:
    status = response.status_code

    if not response.is_success:
        raise ConfluenceHTTPError(
            f"Error from server. Status code: {status}. {_error_detail(response)}",
            status,
        )

    if not response.content:
        return {}

    try:
        return response.json()
    except ValueError as e:
        raise ActionFailure(
            f"Unable to parse JSON response. Status code: {status}"
        ) from e


def _error_detail(response: httpx2.Response) -> str:
    """Pick a short, readable reason out of an error reply.

    Confluence Cloud v2 sends {"errors": [{"title": ..., "detail": ...}]}, older
    endpoints and the Atlassian gateway send {"message": ...}, and proxies may send
    HTML.
    """
    if response.is_redirect:
        location = response.headers.get("Location", "")
        return f"The server redirected the request to {location}. Check the asset's Base URL and Base Path."

    try:
        body = response.json()
    except ValueError:
        body = None

    if isinstance(body, dict):
        errors = body.get("errors")
        if isinstance(errors, list) and errors:
            reasons = []
            for error in errors:
                if not isinstance(error, dict):
                    continue
                parts = [error.get("title"), error.get("detail")]
                reason = ": ".join(str(part) for part in parts if part)
                if reason:
                    reasons.append(reason)
            if reasons:
                return _shorten("; ".join(reasons))
        message = body.get("message")
        if message:
            return _shorten(str(message))

    # Not JSON (or JSON without an error text): fall back to the plain text,
    # with any HTML tags removed
    text = re.sub(r"<[^>]+>", " ", response.text)
    text = " ".join(text.split())
    return _shorten(text) if text else "No error details in the response."


def _shorten(text: str) -> str:
    if len(text) > MAX_ERROR_TEXT_LENGTH:
        return text[:MAX_ERROR_TEXT_LENGTH] + "..."
    return text


def resolve_space_id(asset: Asset, space_key: str) -> str:
    """Return the numeric space ID that the v2 API needs for a space key.

    The app's parameters take a space key (for example "TST"), but v2 endpoints
    only accept a space ID. Releases 3.0.0 to 3.0.6 sent the parameter as the
    space ID, so only a numeric ID worked there; a numeric ID is still accepted.
    """
    key = space_key.strip()
    if not key:
        raise ActionFailure("Space key is required")

    body = confluence_request(
        asset, "GET", SPACES_ENDPOINT, params={"keys": key, "limit": 1}
    )
    results = body.get("results") if isinstance(body, dict) else None
    if results and isinstance(results[0], dict) and results[0].get("id"):
        return str(results[0]["id"])

    if key.isdigit():
        try:
            space = confluence_request(asset, "GET", f"{SPACES_ENDPOINT}/{key}")
        except ConfluenceHTTPError as e:
            # Only "no such space" means not found; report outages, rate limits
            # and other errors as they are
            if e.status_code not in (400, 404):
                raise
            space = None
        if isinstance(space, dict) and space.get("id"):
            return str(space["id"])

    raise ActionFailure(
        f"Space not found: {space_key}. Check the space key and that the asset's "
        "user can view the space."
    )
