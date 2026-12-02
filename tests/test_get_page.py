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
"""Checks the get page action against a fake Confluence server."""

import pytest
from soar_sdk.action_results import ActionResult
from soar_sdk.exceptions import ActionFailure

from src.actions.get_page import GetPageOutput, GetPageParams, get_page, get_page_action

from .conftest import PAGE_LIST, UNAUTHORIZED, WIKI_BASE


def test_get_page_filters_by_space_id_and_title(confluence, soar, asset) -> None:
    # Legacy 3.0.x sent spaceKey, which the v2 API ignores, so it searched every space
    confluence.add_space()
    confluence.reply("GET", "pages", 200, PAGE_LIST)

    get_page(GetPageParams(space_key="TST", title="Shift Log 2"), soar, asset)

    [lookup] = confluence.calls_to("GET", "pages")
    assert lookup.params == {
        "space-id": "98307",
        "title": "Shift Log 2",
        "status": "current",
        "body-format": "storage",
    }


def test_get_page_keeps_the_results_list(confluence, soar, asset) -> None:
    # The app's datapaths (and the app tests) read data.*.results.*.id
    confluence.add_space()
    confluence.reply("GET", "pages", 200, PAGE_LIST)

    output = get_page(GetPageParams(space_key="TST", title="Shift Log 2"), soar, asset)
    stored = output.model_dump(by_alias=True)

    assert isinstance(output, GetPageOutput)
    assert stored["action_status"] == "success"
    # The list reply has no status of its own, so nothing else is added
    assert "status" not in stored
    assert stored["results"][0]["id"] == "65601"
    assert stored["results"][0]["status"] == "current"
    assert stored["results"][0]["body"]["storage"]["value"] == "<p>Shift notes</p>"
    assert stored["_links"]["base"] == WIKI_BASE


def test_get_page_sets_the_summary_to_the_first_page(confluence, soar, asset) -> None:
    confluence.add_space()
    reply = {
        **PAGE_LIST,
        "results": [*PAGE_LIST["results"], {**PAGE_LIST["results"][0], "id": "999"}],
    }
    confluence.reply("GET", "pages", 200, reply)

    get_page(GetPageParams(space_key="TST", title="Shift Log 2"), soar, asset)

    assert soar.summary.page_id == "65601"


def test_page_not_found_fails(confluence, soar, asset) -> None:
    confluence.add_space()
    confluence.reply("GET", "pages", 200, {"results": [], "_links": {}})

    with pytest.raises(ActionFailure) as error:
        get_page(GetPageParams(space_key="TST", title="Missing"), soar, asset)

    assert error.value.message == "Page not found"


def test_unknown_space_fails(confluence, soar, asset) -> None:
    confluence.add_space()

    with pytest.raises(ActionFailure, match="Space not found: invalid key"):
        get_page(GetPageParams(space_key="invalid key", title="x"), soar, asset)


def test_server_error_fails(confluence, soar, asset) -> None:
    confluence.add_space()
    confluence.reply("GET", "pages", 401, UNAUTHORIZED)

    with pytest.raises(ActionFailure, match="Status code: 401"):
        get_page(GetPageParams(space_key="TST", title="x"), soar, asset)


def test_failed_action_shows_parameters_and_failed_status(
    confluence, soar, asset
) -> None:
    confluence.add_space()
    confluence.reply("GET", "pages", 200, {"results": []})
    params = GetPageParams(space_key="TST", title="Missing")

    result = get_page_action(params, soar, asset)

    assert isinstance(result, ActionResult)
    assert result.get_status() is False
    assert result.get_param() == {"space_key": "TST", "title": "Missing"}
    assert result.get_data() == [{"action_status": "failed"}]
    assert result.get_message() == "Action failure in get page: Page not found"


def test_unicode_title_is_sent_as_is(confluence, soar, asset) -> None:
    confluence.add_space()
    confluence.reply("GET", "pages", 200, {"results": []})
    title = "漢©ᇗḈ✔❤╬⎋₯⅏⌛ï دગુж!@#$%^&*)"

    get_page_action(GetPageParams(space_key="TST", title=title), soar, asset)

    [lookup] = confluence.calls_to("GET", "pages")
    assert lookup.params["title"] == title


def test_space_id_given_as_a_number_is_accepted() -> None:
    assert GetPageParams(space_key=98307, title="t").space_key == "98307"
