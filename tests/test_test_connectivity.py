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
"""Checks test connectivity against a fake Confluence server."""

import pytest
from soar_sdk.exceptions import ActionFailure

from src.test_connectivity import run_test_connectivity

from .conftest import NOT_FOUND, SPACE, make_asset


def test_connectivity_lists_one_space(confluence, soar, asset) -> None:
    confluence.reply("GET", "spaces", 200, {"results": [SPACE]})

    run_test_connectivity(soar, asset)

    [call] = confluence.calls
    assert call.url == "https://example.atlassian.net/wiki/api/v2/spaces"
    assert call.params == {"limit": 1}


def test_connectivity_fails_when_login_is_not_accepted(confluence, soar, asset) -> None:
    # Confluence Cloud answers a bad login on this endpoint with 404, not 401
    confluence.reply("GET", "spaces", 404, NOT_FOUND)

    with pytest.raises(ActionFailure) as error:
        run_test_connectivity(soar, asset)

    assert error.value.message == "Error from server. Status code: 404. Not Found"


def test_connectivity_with_empty_base_path_calls_base_url_directly(
    confluence, soar
) -> None:
    # The CI asset had an empty Base Path; legacy then called <Base URL>/spaces
    with pytest.raises(ActionFailure):
        run_test_connectivity(soar, make_asset(base_path=""))

    assert confluence.calls[0].url == "https://example.atlassian.net/spaces"
