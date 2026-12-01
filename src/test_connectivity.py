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
from soar_sdk.abstract import SOARClient
from soar_sdk.logging import getLogger

from .asset import Asset
from .confluence_client import confluence_request
from .consts import SPACES_ENDPOINT

logger = getLogger()


def run_test_connectivity(soar: SOARClient, asset: Asset) -> None:
    # Same check as legacy: list spaces. One is enough to prove the URL and login work
    confluence_request(asset, "GET", SPACES_ENDPOINT, params={"limit": 1})
    logger.progress("Test Connectivity Passed")
