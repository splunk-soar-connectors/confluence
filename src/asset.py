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
from soar_sdk.asset import AssetField, BaseAsset

from .consts import DEFAULT_BASE_PATH


class Asset(BaseAsset):
    # Field names and order match the legacy app, so existing assets keep working
    base_url: str = AssetField(description="Base URL", required=True)
    # Optional with a default of True, like legacy (None also means verify)
    verify_server_cert: bool | None = AssetField(
        description=(
            "Verify the server TLS certificate. Disable only as an explicit, approved "
            "opt-out for an asset whose certificate cannot be verified."
        ),
        default=True,
    )
    username: str = AssetField(description="Username", required=True)
    apitoken: str = AssetField(description="API Token", required=True, sensitive=True)
    base_path: str | None = AssetField(
        description="Base Path", default=DEFAULT_BASE_PATH
    )
