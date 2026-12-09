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
from collections.abc import Callable
from typing import Any

from pydantic import ConfigDict, PrivateAttr, model_validator
from soar_sdk.action_results import ActionOutput, OutputField


class ConfluenceOutput(ActionOutput):
    """Base for outputs built from Confluence REST API replies.

    Legacy stored the whole Confluence reply, so playbooks may read fields that are
    not declared here. Keep undeclared fields instead of dropping them.

    Legacy also stored only the keys Confluence sent. The SDK fills every missing
    optional field with None, so the stored result leaves those out again. A null
    that Confluence really sent is kept.
    """

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    # Keys that were in the data this output was built from
    _sent_keys: frozenset[str] = PrivateAttr(default=frozenset())

    @model_validator(mode="wrap")
    @classmethod
    def _remember_sent_keys(cls, values: Any, handler: Callable) -> Any:
        # Runs before the SDK fills missing fields with None, so it sees the raw keys
        sent_keys = frozenset(values) if isinstance(values, dict) else None
        model = handler(values)
        if sent_keys is not None:
            model._sent_keys = sent_keys
        return model

    def model_dump(self, **kwargs: Any) -> dict:
        return _drop_unsent(self, super().model_dump(**kwargs))


def _drop_unsent(model: ConfluenceOutput, data: dict) -> dict:
    """Remove None fields the source data never had, here and in nested outputs.

    Pydantic does not call a nested model's own model_dump, so walk them here.
    """
    for name, field in type(model).model_fields.items():
        key = field.alias or name
        if key not in data:
            continue
        if name not in model._sent_keys and key not in model._sent_keys:
            if data[key] is None:
                del data[key]
            continue
        value = getattr(model, name)
        if isinstance(value, ConfluenceOutput) and isinstance(data[key], dict):
            _drop_unsent(value, data[key])
        elif isinstance(value, list):
            for item, item_data in zip(value, data[key], strict=False):
                if isinstance(item, ConfluenceOutput) and isinstance(item_data, dict):
                    _drop_unsent(item, item_data)
    return data


def action_status_field() -> Any:
    """The Status table column: "success", or "failed" for a failed action.

    Declare it as the first output field so the column comes right after the
    parameters, where legacy showed the action status.
    """
    return OutputField(example_values=["success", "failed"], column_name="Status")


class VersionOutput(ConfluenceOutput):
    number: int | None = OutputField(example_values=[1])
    message: str | None = OutputField(example_values=[""])
    minor_edit: bool | None = OutputField(alias="minorEdit")
    author_id: str | None = OutputField(
        alias="authorId", example_values=["712020:06d850ce-30c6-4be9-ad64-ab09ef1862af"]
    )
    created_at: str | None = OutputField(
        alias="createdAt", example_values=["2026-12-01T09:05:07.271Z"]
    )


class StorageOutput(ConfluenceOutput):
    representation: str | None = OutputField(example_values=["storage"])
    value: str | None = OutputField(example_values=["<p>Shift log</p>"])


class BodyOutput(ConfluenceOutput):
    storage: StorageOutput | None = None


class ContentLinksOutput(ConfluenceOutput):
    """_links of a page or comment."""

    webui: str | None = OutputField(
        example_values=["/spaces/TST/pages/1703942/Shift+Log"]
    )
    editui: str | None = OutputField(
        example_values=["/pages/resumedraft.action?draftId=1703942"]
    )
    tinyui: str | None = OutputField(example_values=["/x/BgAa"])
    base: str | None = OutputField(
        cef_types=["url"], example_values=["https://example.atlassian.net/wiki"]
    )
