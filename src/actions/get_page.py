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
from ..confluence_client import confluence_request, resolve_space_id
from ..consts import (
    ACTION_STATUS_KEY,
    PAGE_STATUS_CURRENT,
    PAGES_ENDPOINT,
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


class GetPageParams(Params):
    space_key: str = Param(
        description="Key of the space containing the page (a numeric space ID also works)",
        primary=True,
        cef_types=["confluence space key"],
        column_name="Space Key",
    )
    title: str = Param(description="Page title", column_name="Title")

    # Playbooks may pass a numeric space ID as a number
    @field_validator("space_key", mode="before")
    @classmethod
    def _space_key_as_text(cls, value: Any) -> Any:
        return as_id_string(value)


class PageResultOutput(ConfluenceOutput):
    # Field order sets the table column order: Page ID, then Page Status
    id: str | None = OutputField(
        cef_types=["confluence page id"],
        example_values=["65601"],
        column_name="Page ID",
    )
    status: str | None = OutputField(
        example_values=["current"], column_name="Page Status"
    )
    title: str | None = OutputField(example_values=["Shift Log 2"])
    space_id: str | None = OutputField(alias="spaceId", example_values=["98307"])
    parent_id: str | None = OutputField(
        alias="parentId", cef_types=["confluence page id"], example_values=["1703966"]
    )
    parent_type: str | None = OutputField(alias="parentType", example_values=["page"])
    position: int | None = OutputField(example_values=[1])
    author_id: str | None = OutputField(alias="authorId")
    owner_id: str | None = OutputField(alias="ownerId")
    last_owner_id: str | None = OutputField(alias="lastOwnerId")
    created_at: str | None = OutputField(
        alias="createdAt", example_values=["2026-12-01T09:05:07.271Z"]
    )
    version: VersionOutput | None = None
    body: BodyOutput | None = None
    links: ContentLinksOutput | None = OutputField(alias="_links")


class PageListLinksOutput(ConfluenceOutput):
    base: str | None = OutputField(
        cef_types=["url"], example_values=["https://example.atlassian.net/wiki"]
    )
    next: str | None = OutputField(
        example_values=["/wiki/api/v2/pages?cursor=eyJpZCI6IjY1NjAxIn0"]
    )


class GetPageOutput(ConfluenceOutput):
    # Legacy's table had a Status column from the action result; SDK tables only
    # show output fields, so keep it as a field: "success" here, and "failed" from
    # get_page_action when the action fails
    action_status: str | None = action_status_field()
    results: list[PageResultOutput] | None = None
    links: PageListLinksOutput | None = OutputField(alias="_links")


class GetPageSummary(ActionOutput):
    page_id: str | None = OutputField(
        cef_types=["confluence page id"], example_values=["65601"]
    )


def get_page(params: GetPageParams, soar: SOARClient, asset: Asset) -> GetPageOutput:
    space_id = resolve_space_id(asset, params.space_key)

    response = confluence_request(
        asset,
        "GET",
        PAGES_ENDPOINT,
        params={
            "space-id": space_id,
            "title": params.title,
            "status": PAGE_STATUS_CURRENT,
            "body-format": STORAGE_REPRESENTATION,
        },
    )
    results = response.get("results") if isinstance(response, dict) else None
    if not results:
        raise ActionFailure("Page not found")

    first = results[0] if isinstance(results[0], dict) else {}
    page_id = first.get("id")
    soar.set_summary(GetPageSummary(page_id=str(page_id) if page_id else None))

    # Store the whole list reply, like the app's datapaths (data.*.results.*.id)
    # describe, plus the Status column value
    return GetPageOutput(**{**response, ACTION_STATUS_KEY: STATUS_SUCCESS})


def get_page_action(params: GetPageParams, soar: SOARClient, asset: Asset):
    """Get a page by name"""
    # Registered as "get page" (see register_actions). No return annotation on
    # purpose: the output schema comes from output_class=GetPageOutput.
    try:
        return get_page(params, soar, asset)
    except ActionFailure as e:
        return failed_result(
            "get page", params, e, data={ACTION_STATUS_KEY: STATUS_FAILED}
        )
