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

# Used by src/asset.py as the default Base Path for new assets: the Confluence
# Cloud REST API v2, which every action calls.
DEFAULT_BASE_PATH = "/wiki/api/v2"

# Used by src/confluence_client.py for every request, in seconds (same as legacy).
DEFAULT_REQUEST_TIMEOUT = 30

# Used by src/actions/make_request.py: headers a request may not set, because
# the asset supplies the login and the host. Lower case.
MAKE_REQUEST_BLOCKED_HEADERS = frozenset(
    {"authorization", "proxy-authorization", "cookie", "host"}
)

# Used by src/confluence_client.py to cut long error text from the server.
MAX_ERROR_TEXT_LENGTH = 500

# Confluence REST API v2 endpoints, relative to Base URL + Base Path.
# Used by src/test_connectivity.py and src/confluence_client.py (space lookup).
SPACES_ENDPOINT = "spaces"
# Used by src/actions/create_page.py and src/actions/get_page.py.
PAGES_ENDPOINT = "pages"
# Used by src/actions/add_comment.py.
FOOTER_COMMENTS_ENDPOINT = "footer-comments"

# Used by src/actions/add_comment.py: the comment body is sent in Confluence
# storage format, as legacy did.
STORAGE_REPRESENTATION = "storage"

# Used by src/actions/create_page.py and src/actions/get_page.py: only published
# pages, the same as the v1 API that the app's datapaths were written for.
PAGE_STATUS_CURRENT = "current"

# Used by every action for the Status table column (data.*.action_status).
# Legacy tables showed the action's own status there; data.*.status is already
# Confluence's page or comment status ("current"), so a separate key is used.
ACTION_STATUS_KEY = "action_status"
STATUS_SUCCESS = "success"
STATUS_FAILED = "failed"
