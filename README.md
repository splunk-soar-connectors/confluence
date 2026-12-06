# Confluence

Publisher: Splunk <br>
Connector Version: 3.0.6 <br>
Product Vendor: Atlassian <br>
Product Name: Confluence <br>
Minimum Product Version: 7.0.0

This app supports a variety of actions for content generation in Confluence

### Configuration variables

This table lists the configuration variables required to operate Confluence. These variables are specified when configuring a Confluence asset in Splunk SOAR.

VARIABLE | REQUIRED | TYPE | DESCRIPTION
-------- | -------- | ---- | -----------
**base_url** | required | string | Base URL |
**verify_server_cert** | optional | boolean | Verify the server TLS certificate. Disable only as an explicit, approved opt-out for an asset whose certificate cannot be verified. |
**username** | required | string | Username |
**apitoken** | required | password | API Token |
**base_path** | optional | string | Base Path |

### Supported Actions

[test connectivity](#action-test-connectivity) - Validate the asset configuration for connectivity using the supplied configuration <br>
[add comment](#action-add-comment) - Add a comment to an existing page <br>
[create page](#action-create-page) - Create a page in the space <br>
[get page](#action-get-page) - Get a page by name <br>
[make request](#action-make-request) - Call a Confluence REST API endpoint with the asset's login. The action completes for any HTTP status; check the status code in the summary or the status_code output.

## action: 'test connectivity'

Validate the asset configuration for connectivity using the supplied configuration

Type: **test** <br>
Read only: **True**

Basic test for app.

#### Action Parameters

No parameters are required for this action

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

## action: 'add comment'

Add a comment to an existing page

Type: **generic** <br>
Read only: **False**

#### Action Parameters

PARAMETER | REQUIRED | DESCRIPTION | TYPE | CONTAINS
--------- | -------- | ----------- | ---- | --------
**page_id** | required | ID of the page to post comment | string | `confluence page id` |
**body** | required | Comment body text | string | |

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
action_result.parameter.page_id | string | `confluence page id` | |
action_result.parameter.body | string | | |
action_result.data.\*.action_status | string | | success failed |
action_result.data.\*.id | string | | 1703967 |
action_result.data.\*.status | string | | current |
action_result.data.\*.title | string | | Re: Shift Log 3 |
action_result.data.\*.pageId | string | `confluence page id` | 1703966 |
action_result.data.\*.blogPostId | string | | |
action_result.data.\*.parentCommentId | string | | |
action_result.data.\*.version.number | numeric | | 1 |
action_result.data.\*.version.message | string | | |
action_result.data.\*.version.minorEdit | boolean | | True False |
action_result.data.\*.version.authorId | string | | 712020:06d850ce-30c6-4be9-ad64-ab09ef1862af |
action_result.data.\*.version.createdAt | string | | 2026-12-01T09:05:07.271Z |
action_result.data.\*.body.storage.representation | string | | storage |
action_result.data.\*.body.storage.value | string | | <p>Shift log</p> |
action_result.data.\*.\_links.webui | string | | /spaces/TST/pages/1703942/Shift+Log |
action_result.data.\*.\_links.editui | string | | /pages/resumedraft.action?draftId=1703942 |
action_result.data.\*.\_links.tinyui | string | | /x/BgAa |
action_result.data.\*.\_links.base | string | `url` | https://example.atlassian.net/wiki |
action_result.summary.comment_id | string | | 1703999 |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

## action: 'create page'

Create a page in the space

Type: **generic** <br>
Read only: **False**

#### Action Parameters

PARAMETER | REQUIRED | DESCRIPTION | TYPE | CONTAINS
--------- | -------- | ----------- | ---- | --------
**space_key** | required | Key of the space to create the page in (a numeric space ID also works) | string | `confluence space key` |
**title** | required | Page title | string | |
**parent_page_id** | optional | Parent page ID | string | `confluence page id` |

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
action_result.parameter.space_key | string | `confluence space key` | |
action_result.parameter.title | string | | |
action_result.parameter.parent_page_id | string | `confluence page id` | |
action_result.data.\*.action_status | string | | success failed |
action_result.data.\*.id | string | `confluence page id` | 1703942 |
action_result.data.\*.status | string | | current |
action_result.data.\*.title | string | | Shift Log |
action_result.data.\*.spaceId | string | | 98307 |
action_result.data.\*.parentId | string | `confluence page id` | 1703966 |
action_result.data.\*.parentType | string | | page |
action_result.data.\*.position | numeric | | 1 |
action_result.data.\*.authorId | string | | |
action_result.data.\*.ownerId | string | | |
action_result.data.\*.lastOwnerId | string | | |
action_result.data.\*.createdAt | string | | 2026-12-01T09:05:07.271Z |
action_result.data.\*.version.number | numeric | | 1 |
action_result.data.\*.version.message | string | | |
action_result.data.\*.version.minorEdit | boolean | | True False |
action_result.data.\*.version.authorId | string | | 712020:06d850ce-30c6-4be9-ad64-ab09ef1862af |
action_result.data.\*.version.createdAt | string | | 2026-12-01T09:05:07.271Z |
action_result.data.\*.body.storage.representation | string | | storage |
action_result.data.\*.body.storage.value | string | | <p>Shift log</p> |
action_result.data.\*.\_links.webui | string | | /spaces/TST/pages/1703942/Shift+Log |
action_result.data.\*.\_links.editui | string | | /pages/resumedraft.action?draftId=1703942 |
action_result.data.\*.\_links.tinyui | string | | /x/BgAa |
action_result.data.\*.\_links.base | string | `url` | https://example.atlassian.net/wiki |
action_result.summary.page_id | string | `confluence page id` | 1703942 |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

## action: 'get page'

Get a page by name

Type: **investigate** <br>
Read only: **True**

#### Action Parameters

PARAMETER | REQUIRED | DESCRIPTION | TYPE | CONTAINS
--------- | -------- | ----------- | ---- | --------
**space_key** | required | Key of the space containing the page (a numeric space ID also works) | string | `confluence space key` |
**title** | required | Page title | string | |

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
action_result.parameter.space_key | string | `confluence space key` | |
action_result.parameter.title | string | | |
action_result.data.\*.action_status | string | | success failed |
action_result.data.\*.results.\*.id | string | `confluence page id` | 65601 |
action_result.data.\*.results.\*.status | string | | current |
action_result.data.\*.results.\*.title | string | | Shift Log 2 |
action_result.data.\*.results.\*.spaceId | string | | 98307 |
action_result.data.\*.results.\*.parentId | string | `confluence page id` | 1703966 |
action_result.data.\*.results.\*.parentType | string | | page |
action_result.data.\*.results.\*.position | numeric | | 1 |
action_result.data.\*.results.\*.authorId | string | | |
action_result.data.\*.results.\*.ownerId | string | | |
action_result.data.\*.results.\*.lastOwnerId | string | | |
action_result.data.\*.results.\*.createdAt | string | | 2026-12-01T09:05:07.271Z |
action_result.data.\*.results.\*.version.number | numeric | | 1 |
action_result.data.\*.results.\*.version.message | string | | |
action_result.data.\*.results.\*.version.minorEdit | boolean | | True False |
action_result.data.\*.results.\*.version.authorId | string | | 712020:06d850ce-30c6-4be9-ad64-ab09ef1862af |
action_result.data.\*.results.\*.version.createdAt | string | | 2026-12-01T09:05:07.271Z |
action_result.data.\*.results.\*.body.storage.representation | string | | storage |
action_result.data.\*.results.\*.body.storage.value | string | | <p>Shift log</p> |
action_result.data.\*.results.\*.\_links.webui | string | | /spaces/TST/pages/1703942/Shift+Log |
action_result.data.\*.results.\*.\_links.editui | string | | /pages/resumedraft.action?draftId=1703942 |
action_result.data.\*.results.\*.\_links.tinyui | string | | /x/BgAa |
action_result.data.\*.results.\*.\_links.base | string | `url` | https://example.atlassian.net/wiki |
action_result.data.\*.\_links.base | string | `url` | https://example.atlassian.net/wiki |
action_result.data.\*.\_links.next | string | | /wiki/api/v2/pages?cursor=eyJpZCI6IjY1NjAxIn0 |
action_result.summary.page_id | string | `confluence page id` | 65601 |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

## action: 'make request'

Call a Confluence REST API endpoint with the asset's login. The action completes for any HTTP status; check the status code in the summary or the status_code output.

Type: **generic** <br>
Read only: **False**

'make request' action for the app. Used to handle arbitrary HTTP requests with the app's asset

#### Action Parameters

PARAMETER | REQUIRED | DESCRIPTION | TYPE | CONTAINS
--------- | -------- | ----------- | ---- | --------
**http_method** | required | The HTTP method to use for the request. | string | |
**endpoint** | required | Confluence REST API path, added to the asset's Base URL and Base Path (by default /wiki/api/v2). Examples: '/spaces', '/pages/12345', '/pages?title=Shift+Log'. A path starting with /wiki/ is added to the site address only, for the v1 API ('/wiki/rest/api/search?cql=...') or a v2 next-page link ('/wiki/api/v2/pages?cursor=...'). | string | |
**headers** | optional | The headers to send with the request (JSON object). An example is {'Content-Type': 'application/json'} | string | |
**query_parameters** | optional | Parameters to append to the URL (JSON object or query string). An example is ?key=value&key2=value2 | string | |
**body** | optional | The body to send with the request (JSON object). An example is {'key': 'value', 'key2': 'value2'} | string | |
**timeout** | optional | The timeout for the request in seconds. | numeric | |
**verify_ssl** | optional | Not used: the asset's 'Verify the server TLS certificate' setting decides whether the certificate is checked. | boolean | |

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
action_result.parameter.http_method | string | | |
action_result.parameter.endpoint | string | | |
action_result.parameter.headers | string | | |
action_result.parameter.query_parameters | string | | |
action_result.parameter.body | string | | |
action_result.parameter.timeout | numeric | | |
action_result.parameter.verify_ssl | boolean | | |
action_result.data.\*.status_code | numeric | | 200 404 500 |
action_result.data.\*.response_body | string | | {"key": "value"} |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

______________________________________________________________________

Auto-generated Splunk SOAR Connector documentation.

Copyright 2026 Splunk Inc.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing,
software distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and limitations under the License.
