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
"""Checks the add comment action against a fake Confluence server."""

import pytest
from pydantic import ValidationError
from soar_sdk.action_results import ActionResult
from soar_sdk.exceptions import ActionFailure

from src.actions.add_comment import (
    AddCommentOutput,
    AddCommentParams,
    add_comment,
    add_comment_action,
)

from .conftest import CREATED_COMMENT, NOT_FOUND


def test_add_comment_sends_the_legacy_request_body(confluence, soar, asset) -> None:
    confluence.reply("POST", "footer-comments", 200, CREATED_COMMENT)

    add_comment(AddCommentParams(page_id="1703942", body="test comment"), soar, asset)

    [post] = confluence.calls_to("POST", "footer-comments")
    assert post.json == {
        "pageId": "1703942",
        "body": {"storage": {"value": "test comment", "representation": "storage"}},
    }


def test_add_comment_returns_the_comment_and_sets_the_summary(
    confluence, soar, asset
) -> None:
    confluence.reply("POST", "footer-comments", 200, CREATED_COMMENT)

    output = add_comment(
        AddCommentParams(page_id="1703942", body="test comment"), soar, asset
    )
    stored = output.model_dump(by_alias=True)

    assert isinstance(output, AddCommentOutput)
    assert output.page_id == "1703942"
    assert stored["pageId"] == "1703942"
    assert stored["body"]["storage"]["value"] == "test comment"
    assert soar.summary.comment_id == "1703967"
    # Status column value; the comment's own status is kept as Confluence sent it
    assert stored["action_status"] == "success"
    assert stored["status"] == "current"


def test_numeric_page_id_is_accepted() -> None:
    assert AddCommentParams(page_id=33390607, body="x").page_id == "33390607"


def test_blank_page_id_is_rejected() -> None:
    with pytest.raises(ValidationError):
        AddCommentParams(page_id="  ", body="x")


def test_unicode_body_is_sent_as_is(confluence, soar, asset) -> None:
    confluence.reply("POST", "footer-comments", 200, CREATED_COMMENT)
    body = "unicode and special chars string = 漢©ᇗḈ✔❤╬⎋ᾧ҈₯⅏⌛ï دગુж!@#$%^&*)"

    add_comment(AddCommentParams(page_id="1703942", body=body), soar, asset)

    [post] = confluence.calls_to("POST", "footer-comments")
    assert post.json["body"]["storage"]["value"] == body


def test_unknown_page_fails(confluence, soar, asset) -> None:
    confluence.reply("POST", "footer-comments", 404, NOT_FOUND)

    with pytest.raises(ActionFailure) as error:
        add_comment(AddCommentParams(page_id="1", body="x"), soar, asset)

    assert error.value.message == "Error from server. Status code: 404. Not Found"


def test_reply_without_an_id_fails(confluence, soar, asset) -> None:
    confluence.reply("POST", "footer-comments", 200, {})

    with pytest.raises(ActionFailure, match="no comment ID returned"):
        add_comment(AddCommentParams(page_id="1", body="x"), soar, asset)


def test_failed_action_keeps_its_parameters(confluence, soar, asset) -> None:
    confluence.reply("POST", "footer-comments", 404, NOT_FOUND)

    result = add_comment_action(AddCommentParams(page_id="1", body="x"), soar, asset)

    assert isinstance(result, ActionResult)
    assert result.get_status() is False
    assert result.get_param() == {"page_id": "1", "body": "x"}
    assert result.get_data() == [{"action_status": "failed"}]
    assert result.get_message() == (
        "Action failure in add comment: Error from server. Status code: 404. Not Found"
    )
