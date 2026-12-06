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
from soar_sdk.action_results import MakeRequestOutput
from soar_sdk.app import App

from .add_comment import AddCommentOutput, AddCommentSummary, add_comment_action
from .create_page import CreatePageOutput, CreatePageSummary, create_page_action
from .get_page import GetPageOutput, GetPageSummary, get_page_action
from .make_request import make_request_action


def register_actions(app: App) -> App:
    """Register every Confluence action on the given app and return it.

    Names, identifiers, types and read-only flags match the legacy app, so
    playbooks keep working. Each action shows its results in a table, as before.
    """
    app.register_action(
        action=add_comment_action,
        name="add comment",
        identifier="add_comment",
        output_class=AddCommentOutput,
        description="Add a comment to an existing page",
        action_type="generic",
        read_only=False,
        summary_type=AddCommentSummary,
        render_as="table",
    )
    app.register_action(
        action=create_page_action,
        name="create page",
        identifier="create_page",
        output_class=CreatePageOutput,
        description="Create a page in the space",
        action_type="generic",
        read_only=False,
        summary_type=CreatePageSummary,
        render_as="table",
    )
    app.register_action(
        action=get_page_action,
        name="get page",
        identifier="get_page",
        output_class=GetPageOutput,
        description="Get a page by name",
        action_type="investigate",
        read_only=True,
        summary_type=GetPageSummary,
        render_as="table",
    )
    # New in the SDK app: the SDK's standard make request action
    app.make_request(output_class=MakeRequestOutput)(make_request_action)
    return app
