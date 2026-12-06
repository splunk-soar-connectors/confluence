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
"""Checks how the actions and asset are registered, which is what ends up in manifest.json."""

import pytest

from src.app import app
from src.asset import Asset


def _action(identifier: str) -> dict:
    return app.actions_manager.get_action(identifier).meta.model_dump()


def _datapaths(identifier: str) -> set[str]:
    return {field["data_path"] for field in _action(identifier)["output"]}


def _columns(identifier: str) -> list[tuple[str, str]]:
    fields = [f for f in _action(identifier)["output"] if "column_name" in f]
    fields.sort(key=lambda f: f["column_order"])
    return [(f["column_name"], f["data_path"]) for f in fields]


def test_app_has_the_legacy_actions_and_make_request() -> None:
    assert set(app.actions_manager.get_actions()) == {
        "test_connectivity",
        "add_comment",
        "create_page",
        "get_page",
        # New in the SDK app
        "make_request",
    }


def test_make_request_returns_status_and_body() -> None:
    action = app.actions_manager.get_action("make_request").meta.model_dump()

    assert action["action"] == "make request"
    assert action["type"] == "generic"
    assert action["read_only"] is False
    assert {
        "action_result.data.*.status_code",
        "action_result.data.*.response_body",
    } <= {field["data_path"] for field in action["output"]}


@pytest.mark.parametrize(
    "identifier, name, action_type, read_only",
    [
        ("add_comment", "add comment", "generic", False),
        ("create_page", "create page", "generic", False),
        ("get_page", "get page", "investigate", True),
    ],
)
def test_actions_match_legacy(identifier, name, action_type, read_only) -> None:
    action = _action(identifier)

    assert action["action"] == name
    assert action["type"] == action_type
    assert action["read_only"] is read_only
    assert action["render"] == {"type": "table"}


def test_parameters_match_legacy() -> None:
    create = _action("create_page")["parameters"]
    get = _action("get_page")["parameters"]
    comment = _action("add_comment")["parameters"]

    assert list(create) == ["space_key", "title", "parent_page_id"]
    assert create["space_key"]["required"] is True
    assert create["parent_page_id"]["required"] is False
    assert create["parent_page_id"]["contains"] == ["confluence page id"]
    assert list(get) == ["space_key", "title"]
    assert get["space_key"]["contains"] == ["confluence space key"]
    assert list(comment) == ["page_id", "body"]
    assert comment["page_id"]["contains"] == ["confluence page id"]


def test_get_page_table_columns_match_the_app_tests() -> None:
    assert _columns("get_page") == [
        ("Space Key", "action_result.parameter.space_key"),
        ("Title", "action_result.parameter.title"),
        ("Status", "action_result.data.*.action_status"),
        ("Page ID", "action_result.data.*.results.*.id"),
        ("Page Status", "action_result.data.*.results.*.status"),
    ]


def test_create_page_and_add_comment_table_columns() -> None:
    # Status comes after the parameters, as in legacy. It reads data.*.action_status
    # because data.*.status is Confluence's own page or comment status ("current").
    # Parent Page ID is last, not first as in legacy: SDK columns follow the
    # parameter order, and the form order (space key, title, parent) wins.
    assert _columns("create_page") == [
        ("Space Key", "action_result.parameter.space_key"),
        ("Title", "action_result.parameter.title"),
        ("Parent Page ID", "action_result.parameter.parent_page_id"),
        ("Status", "action_result.data.*.action_status"),
    ]
    assert _columns("add_comment") == [
        ("Page ID", "action_result.parameter.page_id"),
        ("Body", "action_result.parameter.body"),
        ("Status", "action_result.data.*.action_status"),
    ]


@pytest.mark.parametrize(
    "identifier, legacy_datapaths",
    [
        (
            "create_page",
            {
                "action_result.data.*.id",
                "action_result.data.*.status",
                "action_result.data.*.title",
                "action_result.data.*.version.number",
                "action_result.data.*.version.minorEdit",
                "action_result.data.*.version.message",
                "action_result.data.*.body.storage.value",
                "action_result.data.*.body.storage.representation",
                "action_result.data.*._links.webui",
                "action_result.data.*._links.tinyui",
                "action_result.data.*._links.base",
                "action_result.summary.page_id",
            },
        ),
        (
            "get_page",
            {
                "action_result.data.*.results.*.id",
                "action_result.data.*.results.*.status",
                "action_result.data.*.results.*.title",
                "action_result.data.*.results.*.body.storage.value",
                "action_result.data.*.results.*.body.storage.representation",
                "action_result.data.*.results.*._links.webui",
                "action_result.data.*.results.*._links.tinyui",
                "action_result.data.*._links.base",
                "action_result.summary.page_id",
            },
        ),
        (
            "add_comment",
            {
                "action_result.data.*.id",
                "action_result.data.*.status",
                "action_result.data.*.title",
                "action_result.data.*.version.number",
                "action_result.data.*.body.storage.value",
                "action_result.data.*._links.webui",
                "action_result.data.*._links.base",
                "action_result.summary.comment_id",
            },
        ),
    ],
)
def test_legacy_datapaths_that_v2_still_fills_are_kept(
    identifier, legacy_datapaths
) -> None:
    assert legacy_datapaths <= _datapaths(identifier)


def test_page_id_datapaths_are_marked_for_contextual_actions() -> None:
    outputs = {f["data_path"]: f.get("contains") for f in _action("get_page")["output"]}

    assert outputs["action_result.data.*.results.*.id"] == ["confluence page id"]
    assert outputs["action_result.summary.page_id"] == ["confluence page id"]


def test_asset_fields_match_legacy() -> None:
    fields = Asset.model_fields

    assert list(fields) == [
        "base_url",
        "verify_server_cert",
        "username",
        "apitoken",
        "base_path",
    ]
    assert fields["verify_server_cert"].default is True
    assert fields["base_path"].default == "/wiki/api/v2"
    assert fields["apitoken"].json_schema_extra["sensitive"] is True


def test_test_connectivity_keeps_the_legacy_description() -> None:
    action = _action("test_connectivity")

    assert action["description"] == (
        "Validate the asset configuration for connectivity using the supplied configuration"
    )
