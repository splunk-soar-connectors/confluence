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
"""Checks the create page action against a fake Confluence server."""

import pytest
from soar_sdk.action_results import ActionResult
from soar_sdk.exceptions import ActionFailure

from src.actions.create_page import (
    CreatePageOutput,
    CreatePageParams,
    create_page,
    create_page_action,
)

from .conftest import CREATED_PAGE, DUPLICATE_TITLE, SPACE


def test_create_page_sends_the_space_id_not_the_key(confluence, soar, asset) -> None:
    # Legacy 3.0.x sent the key as spaceId, which the v2 API rejects
    confluence.add_space()
    confluence.reply("POST", "pages", 200, CREATED_PAGE)

    create_page(CreatePageParams(space_key="TST", title="Shift Log"), soar, asset)

    [post] = confluence.calls_to("POST", "pages")
    assert post.json == {"spaceId": "98307", "status": "current", "title": "Shift Log"}


def test_create_page_sends_the_parent_as_parent_id(confluence, soar, asset) -> None:
    # Legacy 3.0.x sent "parent_page_id", which the v2 API ignores
    confluence.add_space()
    confluence.reply("POST", "pages", 200, CREATED_PAGE)

    params = CreatePageParams(
        space_key="TST", title="Shift Log", parent_page_id="65601"
    )
    create_page(params, soar, asset)

    [post] = confluence.calls_to("POST", "pages")
    assert post.json["parentId"] == "65601"
    assert "parent_page_id" not in post.json


@pytest.mark.parametrize("parent", ["", "   ", None])
def test_blank_parent_is_not_sent(confluence, soar, asset, parent) -> None:
    confluence.add_space()
    confluence.reply("POST", "pages", 200, CREATED_PAGE)

    params = CreatePageParams(space_key="TST", title="Shift Log", parent_page_id=parent)
    create_page(params, soar, asset)

    [post] = confluence.calls_to("POST", "pages")
    assert "parentId" not in post.json


def test_numeric_parent_page_id_is_accepted() -> None:
    # The app tests pass parent_page_id as a number
    params = CreatePageParams(space_key="TST", title="t", parent_page_id=33390595)

    assert params.parent_page_id == "33390595"


def test_space_id_given_as_a_number_is_accepted() -> None:
    # 3.0.x only worked with a numeric space ID, so playbooks may pass a number
    params = CreatePageParams(space_key=98307, title="t")

    assert params.space_key == "98307"


def test_numeric_space_id_still_works(confluence, soar, asset) -> None:
    confluence.add_space()
    confluence.reply("POST", "pages", 200, CREATED_PAGE)

    create_page(CreatePageParams(space_key="98307", title="Shift Log"), soar, asset)

    [post] = confluence.calls_to("POST", "pages")
    assert post.json["spaceId"] == "98307"


def test_create_page_returns_the_page_and_sets_the_summary(
    confluence, soar, asset
) -> None:
    confluence.add_space()
    confluence.reply("POST", "pages", 200, CREATED_PAGE)

    output = create_page(
        CreatePageParams(space_key="TST", title="Shift Log"), soar, asset
    )

    assert isinstance(output, CreatePageOutput)
    assert output.id == "1703942"
    assert output.space_id == "98307"
    assert output.links.webui == "/spaces/TST/pages/1703942/Shift+Log"
    assert soar.summary.page_id == "1703942"


def test_stored_page_keeps_confluence_keys(confluence, soar, asset) -> None:
    confluence.add_space()
    confluence.reply("POST", "pages", 200, CREATED_PAGE)

    output = create_page(
        CreatePageParams(space_key="TST", title="Shift Log"), soar, asset
    )
    stored = output.model_dump(by_alias=True)

    assert stored["spaceId"] == "98307"
    assert stored["_links"]["webui"] == "/spaces/TST/pages/1703942/Shift+Log"
    # Undeclared keys Confluence sent are kept, like legacy kept the whole reply
    assert stored["_links"]["edituiv2"] == "/spaces/TST/pages/edit-v2/1703942"
    # Status column value; the page's own status is kept as Confluence sent it
    assert stored["action_status"] == "success"
    assert stored["status"] == "current"
    # A null Confluence really sent is kept
    assert stored["lastOwnerId"] is None


def test_unknown_space_fails_before_creating(confluence, soar, asset) -> None:
    confluence.add_space()

    with pytest.raises(ActionFailure) as error:
        create_page(CreatePageParams(space_key="invalid key", title="t"), soar, asset)

    assert error.value.message.startswith("Space not found: invalid key.")
    assert confluence.calls_to("POST", "pages") == []


def test_duplicate_title_fails_with_confluence_reason(confluence, soar, asset) -> None:
    confluence.add_space()
    confluence.reply("POST", "pages", 400, DUPLICATE_TITLE)

    with pytest.raises(ActionFailure) as error:
        create_page(CreatePageParams(space_key="TST", title="Shift Log"), soar, asset)

    assert "Status code: 400" in error.value.message
    assert "already exists" in error.value.message


def test_reply_without_an_id_fails(confluence, soar, asset) -> None:
    confluence.add_space()
    confluence.reply("POST", "pages", 200, {})

    with pytest.raises(ActionFailure, match="no page ID returned"):
        create_page(CreatePageParams(space_key="TST", title="Shift Log"), soar, asset)


def test_action_returns_the_output_on_success(confluence, soar, asset) -> None:
    confluence.add_space(SPACE)
    confluence.reply("POST", "pages", 200, CREATED_PAGE)

    result = create_page_action(
        CreatePageParams(space_key="TST", title="Shift Log"), soar, asset
    )

    assert isinstance(result, CreatePageOutput)


def test_failed_action_keeps_its_parameters(confluence, soar, asset) -> None:
    # So the results table shows what was asked for, as legacy did
    confluence.add_space()
    params = CreatePageParams(space_key="NOPE", title="Shift Log", parent_page_id="1")

    result = create_page_action(params, soar, asset)

    assert isinstance(result, ActionResult)
    assert result.get_status() is False
    assert result.get_param() == {
        "space_key": "NOPE",
        "title": "Shift Log",
        "parent_page_id": "1",
    }
    assert result.get_data() == [{"action_status": "failed"}]
    assert result.get_message().startswith(
        "Action failure in create page: Space not found: NOPE."
    )
