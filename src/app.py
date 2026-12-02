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
from soar_sdk.app import App

from .actions import register_actions
from .asset import Asset
from .test_connectivity import run_test_connectivity


def create_confluence_app() -> App:
    app = App(
        name="Confluence",
        app_type="information",
        logo="logo_atlassian.svg",
        logo_dark="logo_atlassian_dark.svg",
        product_vendor="Atlassian",
        product_name="Confluence",
        publisher="Splunk",
        appid="2f12181c-e6aa-49c9-82e3-93580798a90f",
        fips_compliant=True,
        encrypt_cache_state=True,
        encrypt_ingest_state=True,
        asset_cls=Asset,
    )

    @app.test_connectivity()
    def test_connectivity(soar: SOARClient, asset: Asset) -> None:
        """Validate the asset configuration for connectivity using the supplied configuration"""
        run_test_connectivity(soar, asset)

    return register_actions(app)


app: App = create_confluence_app()


if __name__ == "__main__":
    app.cli()
