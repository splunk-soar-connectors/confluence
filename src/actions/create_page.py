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
)
from ..outputs import (
    BodyOutput,
    ConfluenceOutput,
    ContentLinksOutput,
    VersionOutput,
    action_status_field,
)
from ..results import as_id_string, failed_result


class CreatePageParams(Params):
    # Field order sets both the form order (as legacy) and the table column order
    space_key: str = Param(
        description="Key of the space to create the page in (a numeric space ID also works)",
        primary=True,
        cef_types=["confluence space key"],
        column_name="Space Key",
    )
    title: str = Param(description="Page title", column_name="Title")
    parent_page_id: str | None = Param(
        description="Parent page ID",
        required=False,
        primary=True,
        cef_types=["confluence page id"],
        column_name="Parent Page ID",
    )

    # 3.0.x only worked with a numeric space ID, so playbooks may pass it as a number
    @field_validator("space_key", "parent_page_id", mode="before")
    @classmethod
    def _ids_as_text(cls, value: Any) -> Any:
        return as_id_string(value)


class CreatePageOutput(ConfluenceOutput):
    # The Status table column, as in legacy (data.*.status is the page's own status)
    action_status: str | None = action_status_field()
    id: str | None = OutputField(
        cef_types=["confluence page id"], example_values=["1703942"]
    )
    status: str | None = OutputField(example_values=["current"])
    title: str | None = OutputField(example_values=["Shift Log"])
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


class CreatePageSummary(ActionOutput):
    page_id: str | None = OutputField(
        cef_types=["confluence page id"], example_values=["1703942"]
    )


def create_page(
    params: CreatePageParams, soar: SOARClient, asset: Asset
) -> CreatePageOutput:
    space_id = resolve_space_id(asset, params.space_key)

    page: dict[str, Any] = {
        "spaceId": space_id,
        "status": PAGE_STATUS_CURRENT,
        "title": params.title,
    }
    # Without a parent, Confluence puts the page under the space home page
    if params.parent_page_id:
        page["parentId"] = params.parent_page_id

    response = confluence_request(asset, "POST", PAGES_ENDPOINT, json_body=page)
    if not isinstance(response, dict) or not response.get("id"):
        raise ActionFailure("Unexpected response from Confluence: no page ID returned")

    soar.set_summary(CreatePageSummary(page_id=str(response["id"])))
    return CreatePageOutput(**{**response, ACTION_STATUS_KEY: STATUS_SUCCESS})


def create_page_action(params: CreatePageParams, soar: SOARClient, asset: Asset):
    """Create a page in the space"""
    # Registered as "create page" (see register_actions). No return annotation on
    # purpose: the output schema comes from output_class=CreatePageOutput.
    try:
        return create_page(params, soar, asset)
    except ActionFailure as e:
        return failed_result(
            "create page", params, e, data={ACTION_STATUS_KEY: STATUS_FAILED}
        )
