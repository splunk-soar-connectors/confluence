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

from soar_sdk.action_results import ActionResult
from soar_sdk.exceptions import ActionFailure
from soar_sdk.params import Params


def failed_result(
    action_name: str,
    params: Params,
    error: ActionFailure,
    data: dict[str, Any] | None = None,
) -> ActionResult:
    """Build the result of a failed action, keeping its parameters.

    The SDK's own failure result has no parameters, so the results table would show
    a row of None. Legacy showed the parameters the action ran with, so build the
    failed result here with them.
    """
    error.set_action_name(action_name)
    result = ActionResult(status=False, message=str(error), param=params.model_dump())
    if data:
        result.add_data(data)
    return result


def as_id_string(value: Any) -> Any:
    """Accept an ID given as a number, and treat a blank value as not given.

    Playbooks and the app tests pass page IDs (and numeric space IDs) both as text
    and as numbers, and the legacy app accepted both.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str) and not value.strip():
        return None
    return value
