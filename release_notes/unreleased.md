**Unreleased**

* Existing assets must be reviewed after upgrade: the secure default applies when no certificate-verification value is stored, but a persisted disabled value is preserved because it cannot be distinguished from an intentional administrator opt-out. Set **Verify server TLS certificate** to enabled and save each existing asset unless an explicit exception is required.
* Migrated Confluence to the Splunk SOAR SDK app layout
* Added a make request action that calls any Confluence REST API endpoint with the asset's login; the endpoint is a path added to the Base URL and Base Path, or to the site address when it starts with /wiki/ (for the v1 API and v2 next-page links), HTTP error statuses are returned in status_code instead of failing the action, and certificate checking follows the asset's setting
* Raised the minimum supported Splunk SOAR version to 7.0.0
* Removed Python 3.9 support; the app now supports Python 3.13 and 3.15
* New assets default **Base Path** to /wiki/api/v2, the Confluence Cloud REST API v2 that every action calls
* create page and get page now look up the space ID for the given space key, so a space key such as TST works again; a numeric space ID is still accepted
* create page now sends the parent page as parentId, so the page is created under the given parent instead of the space home page
* get page now searches only the given space and returns only current (published) pages, with the page body in storage format
* get page stores the whole page list again (action_result.data.\*.results.\*), as its datapaths describe, so the Page ID and Page Status columns are filled in. Releases 3.0.0 to 3.0.6 stored only the first page, so playbooks that read action_result.data.\*.id or .title from get page must read action_result.data.\*.results.\*.id or .title; action_result.summary.page_id is unchanged
* create page and get page accept a numeric space ID passed as a number
* The Status column in each results table now reads action_result.data.\*.action_status ("success" or "failed"); action_result.data.\*.status is still the page or comment status from Confluence
* In the create page results table, Parent Page ID is now the third column instead of the first
* Results saved before the upgrade show None in the Status column, because they have no action_status value
* Action outputs now list the Confluence Cloud v2 fields (such as spaceId, parentId and createdAt) and drop the Confluence Server v1 fields that v2 never returns; any other field Confluence sends is still stored
* Error messages now show the HTTP status code and Confluence's error title and detail instead of the raw response
* A failed action still shows its parameters in the results table
