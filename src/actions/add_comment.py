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
from typing import Any

from pydantic import field_validator
from soar_sdk.abstract import SOARClient
from soar_sdk.action_results import ActionOutput, OutputField
from soar_sdk.exceptions import ActionFailure
from soar_sdk.params import Param, Params

from ..asset import Asset
from ..confluence_client import confluence_request
from ..consts import (
    ACTION_STATUS_KEY,
    FOOTER_COMMENTS_ENDPOINT,
    STATUS_FAILED,
    STATUS_SUCCESS,
    STORAGE_REPRESENTATION,
)
from ..outputs import (
    BodyOutput,
    ConfluenceOutput,
    ContentLinksOutput,
    VersionOutput,
    action_status_field,
)
from ..results import as_id_string, failed_result


class AddCommentParams(Params):
    page_id: str = Param(
        description="ID of the page to post comment",
        primary=True,
        cef_types=["confluence page id"],
        column_name="Page ID",
    )
    body: str = Param(description="Comment body text", column_name="Body")

    @field_validator("page_id", mode="before")
    @classmethod
    def _page_id_as_text(cls, value: Any) -> Any:
        return as_id_string(value)


class AddCommentOutput(ConfluenceOutput):
    # The Status table column, as in legacy (data.*.status is the comment's own status)
    action_status: str | None = action_status_field()
    id: str | None = OutputField(example_values=["1703967"])
    status: str | None = OutputField(example_values=["current"])
    title: str | None = OutputField(example_values=["Re: Shift Log 3"])
    page_id: str | None = OutputField(
        alias="pageId", cef_types=["confluence page id"], example_values=["1703966"]
    )
    blog_post_id: str | None = OutputField(alias="blogPostId")
    parent_comment_id: str | None = OutputField(alias="parentCommentId")
    version: VersionOutput | None = None
    body: BodyOutput | None = None
    links: ContentLinksOutput | None = OutputField(alias="_links")


class AddCommentSummary(ActionOutput):
    comment_id: str | None = OutputField(example_values=["1703999"])


def add_comment(
    params: AddCommentParams, soar: SOARClient, asset: Asset
) -> AddCommentOutput:
    # Same request body as legacy; the v2 API accepts this nested body form
    comment = {
        "pageId": params.page_id,
        "body": {
            STORAGE_REPRESENTATION: {
                "value": params.body,
                "representation": STORAGE_REPRESENTATION,
            }
        },
    }

    response = confluence_request(
        asset, "POST", FOOTER_COMMENTS_ENDPOINT, json_body=comment
    )
    if not isinstance(response, dict) or not response.get("id"):
        raise ActionFailure(
            "Unexpected response from Confluence: no comment ID returned"
        )

    soar.set_summary(AddCommentSummary(comment_id=str(response["id"])))
    return AddCommentOutput(**{**response, ACTION_STATUS_KEY: STATUS_SUCCESS})


def add_comment_action(params: AddCommentParams, soar: SOARClient, asset: Asset):
    """Add a comment to an existing page"""
    # Registered as "add comment" (see register_actions). No return annotation on
    # purpose: the output schema comes from output_class=AddCommentOutput.
    try:
        return add_comment(params, soar, asset)
    except ActionFailure as e:
        return failed_result(
            "add comment", params, e, data={ACTION_STATUS_KEY: STATUS_FAILED}
        )
