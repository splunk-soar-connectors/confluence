**Unreleased**

* Existing assets must be reviewed after upgrade: the secure default applies when no certificate-verification value is stored, but a persisted disabled value is preserved because it cannot be distinguished from an intentional administrator opt-out. Set **Verify server TLS certificate** to enabled and save each existing asset unless an explicit exception is required.
* Migrated Confluence to the Splunk SOAR SDK app layout
* Added a make request action that calls any Confluence REST API endpoint with the asset's login
* Raised the minimum supported Splunk SOAR version to 7.0.0
* Removed Python 3.9 support; the app now supports Python 3.13 and 3.15
* create page and get page work with a space key again
* create page now creates the page under the given parent page
* get page stores the whole page list, so playbooks must read action_result.data.\*.results.\*.id instead of action_result.data.\*.id
