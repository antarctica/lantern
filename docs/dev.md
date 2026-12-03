# Lantern - Development

## Local development environment

Requirements:

- [Git](https://git-scm.com)
- [UV](https://docs.astral.sh/uv)
- [Prek](https://prek.j178.dev)
- [1Password CLI](https://developer.1password.com/docs/cli/get-started)
  - with access to the *Shared* and *Infrastructure* vaults in the MAGIC team account

Setup:

1. install tools (`brew install git uv prek 1password-cli opentofu`)
1. clone and setup project {1}
1. [Generate](/docs/config.md#generate-an-environment-config-file) an `.env` file
1. initialise [Prek](#prek) pre-commit hook (`prek install`)
1. initialise [Playwright](#playwright-tests) browsers (`uv run playwright install`)

{1}

```shell
% git clone https://gitlab.data.bas.ac.uk/MAGIC/lantern.git
% cd lantern/
% uv sync --all-groups
```

### Development web server

The `serve` [Development Task](#development-tasks) runs a Python
[HTTP Server](https://docs.python.org/3/library/http.server.html) to serve [Static Site](/docs/architecture.md#sites)
content locally.

> [!TIP]
> The web server address, port, document root and basic auth credentials use default values printed on server start up.

The default server has been enhanced to support:

- HTTPS, with a certificate generated using [trustme](https://trustme.readthedocs.io/en/latest/)
- HTTP basic auth, for protected paths and with relevant error handling, for future OpenAPI tests
- explicitly blocking unsupported HTTP methods, for future OpenAPI tests
- handling redirects for paths listed in the [Redirects](/docs/outputs.md#redirects-output) Output CSV
- custom media types for the [Health](/docs/outputs.md#site-health-output) and
  [OpenAPI](/docs/outputs.md#site-api-output) outputs
- permissive [CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS)

> [!NOTE]
> The HTTPS certificate used is intentionally untrusted and will be regenerated each time the `serve` task is run.

### Development publishing

To run BAS Data Catalogue [Publishing Workflows](/docs/usage.md) locally:

1. manually create a named AWS IAM user (`lantern-$USER` e.g. `lantern-conwat`) and add to the `lantern-local-dev`
   group to manage content in [AWS S3 Content Buckets](/docs/infrastructure.md#amazon-web-services)
2. as a GitLab administrator impersonating the GitLab bot user, create a
   [Personal Access Token 🔒](https://gitlab.data.bas.ac.uk/-/profile/personal_access_tokens):
   - token name: `lantern-dev-$USER` (e.g. `lantern-dev-conwat)
   - scopes: *api*
3. for [Trusted Publishing](/docs/architecture.md#trusted-publishing):
   - ensure you can access the catalogue directory within the Ops Data Store web root
   - if needed, create an SSH key and add the public key to the relevant remote authorised keys file
   - if needed, configure SSH to access the relevant server with the relevant credentials automatically {1}
   - if needed, set the umask for this user to `0002` to allow group write permissions on POSIX filesystems
4. set the relevant [Config](/docs/config.md) options in your local `.env` file

{1} E.g. in `~/.ssh/config`:

```text
Host lantern-trusted-content
    HostName server.example.com
    User conwat
    IdentityFile ~/.ssh/lantern_trusted_content.pub
```

Needed for `rsync` to automatically authenticate.

> [!TIP]
> The`IdentityFile` is a public key as a hint for the 1Password SSH agent.

### Development stack

Local versions of services used by Lantern can be run via containers.

Requirements:

- [OrbStack](https://orbstack.dev/)
- [OpenTofu](https://opentofu.org) (installed by OrbStack)

Setup:

- install tools `brew install --cask orbstack opentofu`

Start:

- start stack using the `stack-start` [Development Task](#development-tasks)
- Run [GitLab](#local-stack-gitlab) manual pre-configuration
- Run local Infrastructure as Code using OpenTofu {1}
- Run [GitLab](#local-stack-gitlab) manual post-configuration
- Configure [Algolia](#local-stack-algolia) for local development
- Configure [S3](#local-development-s3) for local development

Stop:

- stop stack using the `stack-stop` [Development Task](#development-tasks)

Reset:

```text
% task stack-stop
% rm -rf ./resources/dev/gitlab/data/
% task stack-start
```

To manipulate the local containers via OrbStack (which acts as a `docker compose` replacement) use:

```text
% docker compose -f ./resources/dev/docker-compose.yml ...
```

{1}

```text
% cd ./resources/dev
% tofu init
% GITLAB_TOKEN=xxx tofu apply
```

### Local stack web server

Part of [Local Development Stack](#development-stack) for the BAS Data Catalogue.

For simulating secure content hosting for [Trusted Publishing](/docs/architecture.md#trusted-publishing):

- set relevant [Config Options](/docs/config.md) in the `.env` file (as a parallel configuration)

Once the [Local Stack](#development-stack) is up, visit:

- [web.dev.orb.local/cat/testing/items](https://user:password@web.dev.orb.local/cat/testing/items)
- [web.dev.orb.local/cat/live/items](https://user:password@web.dev.orb.local/cat/live/items)

> [!NOTE]
> These directory listings are only enabled in local development environments.

### Local stack load balancer

Part of [Local Development Stack](#development-stack) for the BAS Data Catalogue.

For simulating reverse proxying similar to the BAS HAProxy Load Balancer.

To externally test HAProxy request handling:

- Public static hosting (via `serve` dev task):
  - https://haproxy.dev.orb.local/static/txt/heartbeat.txt
  - https://haproxy.dev.orb.local/-/index
- Secure hosting (via `web` service in Local Stack): https://haproxy.dev.orb.local/-/items/ (`user`:`password`)
- Non-proxied fallback: https://haproxy.dev.orb.local/x

> [!TIP]
> Add a `x-use-aws` header (with any/no value) to test public hosting using the non-local AWS testing environment.

To internally test backends within HAProxy using the OrbStack terminal:

```shell
# 'lantern_public_exported' backend: Public static hosting (via `serve` dev task on host)
> curl http://host.docker.internal:9000/static/txt/heartbeat.txt

# 'lantern_public_published' backend: Public static hosting (via AWS testing environment)
> curl -H "x-use-aws: true" http://host.docker.internal:9000/static/txt/heartbeat.txt

# 'lantern_secure' backend: Secure hosting (via `web` service in Local Stack)
> curl -I -u user:password https://haproxy.dev.orb.local/-/items/

# 'dms_fallback' backend: (DMS/non-proxied error)
> curl http://localhost/x
```

To view HAProxy internal stats:

- visit [haproxy.dev.orb.local/haproxy_stats](https://admin:password@haproxy.dev.orb.local/haproxy_stats)

### Local stack GitLab

Part of [Local Development Stack](#development-stack).

Manual pre-configuration:

- once [Local Stack](#development-stack) is up, login to [GitLab](https://gitlab.dev.orb.local) as 'root' {1}
- create a new [Admin User](https://gitlab.dev.orb.local/admin/users/new) for yourself
  - you can use any email address as all messages will be caught in the local email server
- open [Local Email Server](https://mail.dev.orb.local) and follow the link in signup email to set a password
- create a [Personal Access Token](https://gitlab.dev.orb.local/-/user_settings/personal_access_tokens) for this user:
  - token name: `lantern-dev-tf`
  - scopes: `api`, `sudo`

> [!TIP]
> Use this token to run the Terraform configuration for the local stack, as per {1} in
> [Local development stack](#development-stack).

Manual post-configuration:

- impersonate the [Lantern Bot User](https://gitlab.dev.orb.local/admin/users/lantern_bot)
- create a [Personal Access Token](https://gitlab.dev.orb.local/-/user_settings/personal_access_tokens):
  - token name: 'local-env'
  - scopes: `api`
- set relevant [Config Options](/docs/config.md) in the `.env` file (as a parallel configuration)
- run the `bootstrap-records` [Development Task](#development-tasks)

> [!TIP]
> The [`truststore`](https://pypi.org/project/truststore/) dev dependency is used to trust the OrbStack local CA in
> the GitLab Store.

{1} Root password:

```shell
% docker compose -f ./resources/dev/docker-compose.yml exec -it gitlab grep 'Password:' /etc/gitlab/initial_root_password
```

### Local stack Algolia

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

[Algolia](/docs/architecture.md#algolia) cannot be run locally as part of a development environment. Instead:

- create a separate Algolia application if needed
- set relevant [Config Options](/docs/config.md) in the `.env` file (as a parallel configuration)
- run the `search-reindex` [Development Task](#development-tasks)

### Local development S3

> [!CAUTION]
> No local stand in for S3 is available. Ensure not to export any content.

If this is needed, create a separate S3 bucket and set relevant [Config Options](/docs/config.md) in the `.env` file.

### Local stack PyCharm

[Tests](#pytest) Run/Debug configuration:

- type: *pytest*
- run type: *script*
- run target: *./tests*
- working directory: *./*

## Development tasks

[Taskipy](https://github.com/taskipy/taskipy?tab=readme-ov-file#general) is used to define development tasks, such as
running tests and rebuilding site styles. These tasks are akin to NPM scripts or similar concepts.

Run `task --list` (or `uv run task --list`) for available commands.

Run `task [task]` (`uv run task [task]`) to run a specific task.

See [Adding development tasks](#adding-development-tasks) for how to add new tasks.

> [!TIP]
> If offline, use `uv run --offline task ...` to avoid lookup errors trying to the unconstrained build system
> requirements in `pyproject.toml`, which is a [Known Issue](https://github.com/astral-sh/uv/issues/5190) within UV.

### Development tasks config

The `tasks._record_utils.ExtraConfig` class extends the main [`lantern.Config`](/docs/config.md) class with extra
config options used by development tasks.

> [!NOTE]
> These extra variables are prefixed with `X` rather than `LANTERN_`.

<!-- pyml disable md013 -->
| Option                                 | Type         | Required | Sensitive | Since Version | Summary                                                                   | Example                                      |
|----------------------------------------|--------------|----------|-----------|---------------|---------------------------------------------------------------------------|------------------------------------------------|
| `X_ADMIN_METADATA_SIGNING_KEY_PRIVATE` | JSON Web Key | Yes      | Yes       | v0.4.x        | JSON Web Key (JWK) for updating administrative metadata                   | `'{"kid": "magic_metadata_signing_key", ...}'` |
| `X_AGOL_CLIENT_ID`                     | String       | Yes      | No        | v0.6.x        | Client ID for AGOL OAuth application for accessing and updating items     | `'xxx'`                                        |
| `X_AGOL_CLIENT_SECRET`                 | String       | Yes      | Yes       | v0.6.x        | Client secret for AGOL OAuth application for accessing and updating items | `'xxx'`                                        |
| `X_DEPOSIT_CLIENT_ID`                  | String       | Yes      | No        | v0.16.x       | Client ID for Entra app registration for depositing file artefacts        | `'xxx'`                                        |
| `X_DEPOSIT_CLIENT_SECRET`              | String       | Yes      | Yes       | v0.16.x       | Client secret for Entra app registration for depositing file artefacts    | `'xxx'`                                        |
| `X_DEPOSIT_GROUPS_MAPPING`             | Dict         | Yes      | No        | v0.16.x       | JSON encoded `dict[str, list[str]`, may be empty                          | `{"x": ["123"]}`                             |
| `X_DEPOSIT_LIBRARY_NAME`               | String       | Yes      | No        | v0.16.x       | Library name within SharePoint site used for depositing file artefacts    | `'xxx'`                                        |
| `X_DEPOSIT_PROXY_URL`                  | String       | No       | No        | v0.16.x       | Base URL for access proxy to access unrestricted file artefacts           | `'https://example.com'`                        |
| `X_DEPOSIT_SITE_ID`                    | String       | Yes      | No        | v0.16.x       | ID for SharePoint site used for depositing file artefacts                 | `'xxx'`                                        |
| `X_DEPOSIT_TENANT_ID`                  | String       | Yes      | No        | v0.16.x       | Tenancy ID for Entra app registration for depositing file artefacts       | `'xxx'`                                        |
<!-- pyml enable md013 -->

> [!WARNING]
> These config options are not validated. Manually ensure any options needed by a task are set.

### Record upgrade tasks

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

A mini-framework is available for bulk updating records. It consists of:

1. a `RecordUpgrade` class which modifies a record as needed and tracks changes
2. a `RecordsReport` class for compiling changes made to a set of records into a Markdown formatted report
3. a `RecordsIO` class for reading and writing records, initially from a Store, then to a local directory for processing
4. a `Upgradamatron` class for coordinating an overall upgrade, inc. initialising, upgrading and reporting

These classes are wrapped in a development task configured with a relevant local directory and name (`YYYY-MM`).

Each upgrade SHOULD use a separate development task with copies of these classes, modified as needed. Only the most
recent development task SHOULD be kept but all MUST be checked in for future reference.

Upgrade methods should be largely atomic, focusing on one logical change. Changes MUST be tracked for inclusion in the
upgrade report. Non-changes SHOULD be tracked via the logger at debug level for troubleshooting.

> [!TIP]
> Typically only the `RecordUpgrade` class will need updating.

See [Usage](/docs/usage.md#upgrading-records) documentation for more information on running an upgrade.

Previous upgrades for reference:

- [2026-02 (initial) 🛡️](https://gitlab.data.bas.ac.uk/MAGIC/lantern/-/blob/5aef254028552c44e5c9b6b8e1625a99101da693/tasks/records_upgrade_2026_02.py)

## Contributing

All changes except minor tweaks (typos, comments, etc.) MUST:

- be included in the [Change Log](/CHANGELOG.md)
- comply with the [Linting](#linting) and [Testing](#testing) requirements as enforced in [CI](#continuous-integration)

### Conventions

- all deployable code SHOULD be contained in the `lantern` package
- `Path.resolve()` SHOULD be used to display or log file/directory paths
- logging SHOULD be used to record how actions progress, using the app logger (`logger = logging.getLogger('lantern')`)
- `lantern.utils.get_jinja_env()` SHOULD be used to get a Jinja2 environment to avoid recompiling macros
- `@cached_property` SHOULD be used for expensive properties that don't change during the lifetime of a class
- `from __future__ import annotations` and `if TYPE_CHECKING` SHOULD be used for future proofing later Python versions
- extensions to third party dependencies SHOULD be:
  - created in `lantern.lib`
  - documented in [Libraries](/docs/libraries.md)
  - tested in `tests.lib_tests`
- extensions for use in other tools and dependencies SHOULD be:
  - created in `lantern.contrib`
  - documented in [Contrib](/docs/contrib.md)
  - tested in `tests.contrib_tests`

### Adding configuration options

In the `lantern.Config` class:

- define a new property with a relevant validation method if needed
- add property to `ConfigDumpSafe` typed dict
- add property to `dumps_safe()` method

In the [Configuration](/docs/config.md) documentation:

- add to the [Options Table](/docs/config.md#config-options) (in alphabetical order)
- if needed, add a subsection to explain the option in more detail

If configurable:

- update the `.env.tpl` template and any existing `.env` files
- update the `[tool.pytest_env]` section in `pyproject.toml`

In the `tests.lantern_tests.test_config` module:

- update the expected response in the `test_dumps_safe` method
- if validated, update and/or add `test_validate_` tests as needed
- if configurable, update the `test_configurable_property` method
- update or create other tests as needed

Check if downstream resources need updating:

- [Contrib Modules](/docs/contrib.md)
- [Ansible Role](/docs/deployment.md#ansible-role)

### Adding catalogue item types

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

To enable additional hierarchy levels to be shown within [Catalogue Items](/docs/models.md#catalogue-items).

Agree the use of new types:

1. if types are not members of the ISO 19115 `MD_ScopeCode` code list, create and agree a proposal to add locally in the
   [BAS Metadata Standards 🛡️](https://gitlab.data.bas.ac.uk/uk-pdc/metadata-infrastructure/metadata-standards) project
2. revise requirement 03 in the MAGIC Discovery Profile and map to a [Super Type](/docs/models.md#item-super-types)
   via a proposal in the [MAGIC Data Management 🛡️](https://gitlab.data.bas.ac.uk/MAGIC/data-management) project

Update record schemas in the [BAS Metadata Library](https://github.com/antarctica/metadata-library) to allow the new
types in records:

1. if needed, add types to the `hierarchy_level` enum in the ISO 19115 JSON Schema
2. add the types to the relevant super type enum in the MAGIC Discovery Profile JSON Schema
3. release a new version of the library and update the dependency in this project

Within this project, for each new item type:

- if a new local level, update the `lantern.lib.metadata_library.models.record.enums.HierarchyLevelCode` enum
- set a formatted value/label in:
  - the `lantern.models.item.base.enums.ResourceTypeLabel` enum
  - `src/lantern/resources/templates/_assets/json/openapi.json.j2`
    (`components.schemas.publicWebsiteSearchItems.content.type` enum)
- update the `lantern.models.item.catalogue.enums.ResourceTypeIcon` enum to set an accompanying icon
- if the new type is a 'container' [Super Type](/docs/models.md#item-super-types):
  - add the `HierarchyLevelCode` member to the `lantern.models.item.catalogue.const.CONTAINER_SUPER_TYPES` list
  - update `tests.lantern_tests.models.item.catalogue.test_item_catalogue.TestItemCatalogue.test_super_type`
- if the new type is included in citations:
  - update the `lantern.lib.metadata_library.models.record.presets.citation.CitationHierarchyLevelCode` enum
  - update `tests.lib_tests.metadata_library.models.record.presets.test_citation.TestMakeMagicCitation.test_citation`
- if the new type introduces a new [Item Alias Prefix](/docs/models.md#item-aliases):
  - update the `prefixes` mapping in `lantern.models.record.record.Record._validate_aliases()` to set allowed aliases
  - update the allowed prefixes table in the [Record requirements](/docs/models.md#record-requirements) docs
  - add new paths for prefixes in the [OpenAPI Definition](/docs/site.md#openapi-definition)
    - update `expected_redirects` in `lantern_tests.x_e2e.test_api.test_api` to match
  - update static site endpoints in [Reverse Proxying](/docs/setup.md#reverse-proxying) and `resources/dev/haproxy` to
    include new prefixes, and request updating the BAS Load Balancer config to match
- if the new type introduces new item relationships, see [Adding Catalogue Relations](#adding-catalogue-relations)
- add a new [Test Record](#adding-new-test-records) using the new item type, aliases and/or relationships as applicable
- verify new behaviour in a local site build

### Adding properties to items

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

To enable additional metadata elements to be shown within [Catalogue Items](/docs/models.md#catalogue-items).

1. if needed, [Support New Record Properties](/docs/libraries.md#adding-new-record-properties)
1. if needed, update [Item](/docs/models.md#items) classes to process new and/or existing properties
   - existing properties may need updating such as `ItemBase.kv` handling
1. add new properties to the relevant item tab class in `lantern.models.item.catalogue.tabs`
   - work backwards to include additional Record properties in the main `lantern.models.item.catalogue` class
   - and/or `lantern.models.item.catalogue.elements` classes
   - amend tests that directly instantiate these classes to include the new property
     - some of these are not obvious where `kwargs` are used to pass properties such as:
       `lantern.models.item.catalogue.special.physical_map.AdditionalInfoTab`
1. update the [Site Template](/docs/site.md#templates) to include the new property as needed
1. add tests as needed for:
   - Record properties
   - Item properties
   - Item Catalogue tab, element and base classes
   - Item templates (static HTML tests and Playwright if needed)
1. if needed, update `lantern.models.checks.RecordChecks` to generate checks for the new property
1. update any relevant record authoring guides to explain how new properties are handled by the Catalogue
1. if a property is required for all items:
   - update the [Record Requirements](/docs/models.md#record-requirements) documentation
   - in future this may include updating a corresponding JSON Schema too
1. amend list of unsupported properties in `/docs/models.md#catalogue-item-limitations` as needed

### Adding distribution formats

To enable additional distribution option formats to be shown within [Catalogue Items](/docs/models.md#catalogue-items).

1. if needed, register a media-type under the Metadata Standards resources site (`metadata-resources.data.bas.ac.uk`)
   - IANA media type representations SHOULD be preferred but not abused or used inaccurately
1. if needed, support new [File](/docs/libraries.md#adding-file-artefact-formats) or service formats
1. create a new class under `lantern.models.item.catalogue.distributions`:
   - inheriting from `Distribution` or a relevant subclass
   - set the `matches` class method to determine an exclusive match for the distribution (typically via media types)
   - add an item to the `lantern.models.item.catalogue.enums.DistributionType` enum for the distribution type
   - update tests under `tests.lantern_tests.models.item.catalogue.test_distributions`
1. add the new class to the `lantern.models.item.catalogue.tabs.DataTab._supported_distributions` list
1. if the distribution should use a collapsible information panel, edit the
   `src/lantern/resources/templates/_macros/_tabs/data.html.j2` macros in the [Site Templates](/docs/site.md#templates):
   - create a new macro for the distribution format
   - update the `panel` macro to call the new macro
   - update the `tests.lantern_tests.templates.macros.test_tabs.TestDataTab.test_data_info` tests
1. include the new distribution format in [Test Records](#test-records):
   - `tests.resources.records/item_cat_data::record`
   - `tests.resources.records/item_cat_checks::record`
1. include the distribution format in the `lantern.models.checks.DistributionChecks` class:
   - if needed, add a new enum member for the check type in:
     - `lantern.models.checks.CheckType`
     - `src/lantern/resources/templates/_assets/json/openapi.json.j2` (`components.schemas.checkData.type` enum)
   - update tests in `tests.models.test_checks.TestDistributionChecks`
1. if needed, add check logic to `lantern.checks.CheckRunner`:
   - update tests in `lantern_tests.test_checks.TestCheckRunner`
1. update the [Item distribution options](/docs/models.md#catalogue-item-supported-distribution-options) docs
1. if adding an ArcGIS distribution option:
   - update `tasks.record_esri` (ensure descriptions are in sync with `item_cat_data` test record)

### Adding catalogue item tabs

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

1. create a new class in `lantern.models.item.catalogue.tabs` inheriting from `lantern.models.item.catalogue.tabs.Tab`
   - set the `anchor`, `title`, `icon` properties
   - add tab specific properties and logic
   - create catalogue specific elements or element subclasses in `lantern.models.item.catalogue.elements` as needed
   - set logic for the `enables` property based on relevant tab properties
2. in `lantern.models.item.catalogue.item.ItemCatalogue`:
   - add a private property returning an instance of the tab class
   - call property in `tabs` property
   - update `default_tab_anchor` property if tab is optional and/or should be shown before additional information tab
3. create a new macro in `lantern.resources.templates._macros.tabs` named after the tab anchor
   - ensure the section ID attribute is set correctly for tab navigation to work
   - populate tab macro as needed
   - create additional macros nearby (if one or two), or under `lantern.resources.templates._macros._tabs`
4. run `tailwind` [Development Task](#development-tasks) to update styles (for tab classes to work)
5. update `lantern_tests.models.item.catalogue.test_tabs` to cover new tab class
6. update `lantern_tests.models.item.catalogue.test_item_catalogue.TestItemCatalogue.test_tabs` to include new tab class
7. update `TestItemCatalogue.test_default_tab_anchor` if tab should be shown before additional information tab
8. updates tests within `lantern_tests.templates` as needed

### Adding catalogue licences

1. update `lantern.models.item.catalogue.enums.Licence`
2. in `src/lantern/resources/templates/_macros/_tabs/licence.html.j2`:
   - create a new macro calling the `licence` macro, named after a lower case version of the Licence enum item
3. create a new test record in `tests.resources.records.item_cat_licence`
4. add test record to:
   - `tests.resources.records.item_cat_collection_all`
   - `tests.resources.stores.fake_records_store.FakeRecordsStore._fake_records`
5. update the `lantern_tests.templates.macros.test_tabs.TestLicenceTab.test_licence` test

### Adding catalogue permissions

1. if needed, register a well known preset in the current [Access Permissions](/README.md#conformance) framework
   - then update the 1Password item representing the permissions framework generically
   - also update the item corresponding to the `X_DEPOSIT_GROUPS_MAPPING` [Config](#development-tasks-config) option
1. if needed, [Support New Access Permissions](/docs/libraries.md#adding-new-well-known-access-permissions) in the
   metadata library
1. update the `lantern.models.item.base.enums.AccessLevel` enum and the associated
  `lantern_tests.models.item.base.test_item_base.TestItemCore.test_admin_access_level` test
1. update the `lantern.models.item.arcgis.item.ItemArcGis.sharing_level` mapping as needed and the associated
   `lantern_tests.models.item.arcgis.test_item_arcgis.TestItemArcGIS.test_sharing_level` test if needed
1. add a preset specific macro and update the `restricted_access` switch macro to call it in the
   `src/lantern/resources/templates/_macros/data_access.html.j2` template
1. update these associated tests:
   - `lantern_tests.templates.macros.test_tabs.TestDataTab.test_restricted_access`
   - `lantern_tests.templates.macros.test_tabs.TestAdminTab.test_item_access`
   - `lantern_tests.templates.macros.test_tabs.TestAdminTab.test_framework_access`
1. create a [Test Record](#adding-new-test-records) with access permissions that evaluate to the new preset
1. regenerate/update any env files to refresh the `X_DEPOSIT_GROUPS_MAPPING` [Config](#development-tasks-config) option
1. update the [`restrict-record`](#development-tasks) development task

### Adding catalogue relations

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

I.e. To support additional aggregation association and initiative combinations.

1. update `lantern.models.item.catalogue.elements.Aggregations` with new properties
   - generally method should be added in pairs (children of, parents of)
   - update tests in `lantern_tests.models.item.catalogue.test_elements.TestAggregations`
1. update the `related` macro in `src/lantern/resources/templates/_macros/_tabs.html.j2`:
   - update tests in `lantern_tests.templates.macros.test_tabs.TestRelatedTab`
1. update relevant test records in `tests.resources.records`
   - you may need to [Add](#adding-new-test-records) new test records

### Adding site pages

1. create new templates in `src/lantern/resources/templates/_views`
2. update `lantern.outputs.site_pages.SitePagesOutput._page_meta` to generate the new page(s)
3. update `lantern_tests.outputs.test_site_pages.TestSitePagesOutput` as needed
4. if needed, update `primary_nav_items` / `secondary_nav_items` in `src/lantern/resources/templates/_macros/site.html.j2`
5. if needed, update the site endpoints list in:
   1. the [Reverse Proxying](/docs/setup.md#reverse-proxying) docs and request any new prefixes from IT
   2. the `resources/dev/haproxy/data_redirect.txt` config to replicate the central load balancer behaviour locally
6. include the new pages in the [OpenAPI Definition](/docs/site.md#openapi-definition)

### Updating styles

> [!IMPORTANT]
> Follow the [Styling Guidelines](/docs/site.md#styling-guidelines) when updating styles.

1. make changes to `src/lantern/resources/templates/_assets/css/main.css.j2`
1. apply classes as necessary to elements in [HTML Templates](/docs/site.md#templates)
1. run the `css` [Development Task](/docs/dev.md#development-tasks) which will:
   - build a temporary [Static Site](/docs/architecture.md#sites) using the [Test Catalogue](#test-catalogue)
   - run the Tailwind compiler against this site output, adding or removing classes based on usage
   - copy the resulting minified CSS to `src/lantern/resources/css/main.css`
1. run the `build-test-records` or `build-records` [Development Task](/docs/dev.md#development-tasks) to rebuild the
   static site
   - needed as builds reference a local copy of `main.css` that will need refreshing

> [!TIP]
> You can run `uv run task css && uv run task build-test-records` to chain these tasks together when iterating changes.

### Updating scripts

1. make changes to `src/lantern/resources/templates/_assets/js/*.js.j2` and/or [Asset Macros](/docs/site.md#asset-macros)
1. if needed, make changes to [HTML Templates](/docs/site.md#templates) and/or [Common Macros](/docs/site.md#common-macros)
1. run the `build-test-records` or `build-records` [Development Task](/docs/dev.md#development-tasks) to rebuild the
   static site
   - needed to include variables from [Site Metadata](/docs/models.md#static-site-metadata)
   - needed as builds reference local copies of these dynamic generated scripts

> [!TIP]
> You can run `task js && task build-test-records` to chain these tasks together when iterating changes.

### Adding development tasks

See the [Taskipy](https://github.com/taskipy/taskipy?tab=readme-ov-file#adding-tasks) documentation.

## Python version

The minimum Python version is 3.12 for compatibility with BAS IT servers.

## Dependencies

### Vulnerability scanning

The [`uv audit`](https://docs.astral.sh/uv/reference/cli/#uv-audit) command checks for known vulnerabilities in
packages using a range of sources, including GitHub and the
[Python Packaging Advisory Database](https://github.com/pypa/advisory-database).

> [!WARNING]
> As with all security tools, `uv audit` is a tool for detecting well-known vulnerabilities, not a guarantee of
> secure dependencies. While `uv audit` is experimental, it's data source is not.

Checks are run automatically in [Continuous Integration](#continuous-integration) when code changes via a commit and
periodically via a scheduled pipeline. Failed checks raise a warning (rather than error) if vulnerabilities are found
to allow fixing in a standalone MR.

> [!TIP]
> To check locally run the `audit` [Development Task](#development-tasks).

To upgrade a specific (in)direct dependency to address a vulnerability (typically via a patch release):

- create an issue and switch to branch
- run `uv lock --upgrade-package $PKG==$FIX_VERSION` (e.g. `uv lock --upgrade-package foo==1.2.3`)
- run `uv sync --all-groups` to apply upgrades
- commit changes

> [!TIP]
> If the fix version has been released within a cool off period, verify the release is safe and add an override under
> `tool.uv.audit` in `pyproject.toml`.

If a vulnerability cannot feasibly/reasonably be resolved, exceptions CAN be added in `pyproject.toml`:

```toml
[tool.uv.audit]
ignore = [
    # $PKG < x.xx (reason)
    "XXX"
]
```

> [!NOTE]
> A task to revisit any exceptions within a reasonable timeframe MUST be recorded and carried out, repeatedly if needed.

### Updating dependencies

#### Python dependencies

To upgrade direct dependencies (including major and minor versions changing functionality):

- create an issue and switch to branch
- run the `outdated` [Development Task](#development-tasks) to list outdated direct packages
- follow https://docs.astral.sh/uv/concepts/projects/sync/#upgrading-locked-package-versions
- note upgrades in the issue
- review any major/breaking upgrades
- run `uv sync --all-groups` to apply upgrades
- run [Tests](#testing) manually
- commit changes

> [!TIP]
> If playwright is upgraded, run `uv run playwright install` locally and update CI image to match new version.
>
> To list all (direct and indirect) outdated dependencies, run `uv tree --outdated`.

#### Bundled Algolia JS dependencies

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

- check the latest version from https://www.npmjs.com/package/algoliasearch (ensuring 7 day cooldown is respected)
  - get minified browser build using: `https://cdn.jsdelivr.net/npm/algoliasearch@{VERSION}/dist/lite/builds/browser.umd.js`
  - replacing `{VERSION}`, e.g. `algoliasearch@5.54.0/dist`
- check latest version from https://www.npmjs.com/package/instantsearch.js (ensuring 7 day cooldown is respected)
  - get minified build https://cdn.jsdelivr.net/npm/instantsearch.js@{VERSION}/dist/instantsearch.production.min.js
  - replacing `{VERSION}`, e.g. `instantsearch.js@4.101.1/dist`
- concatenate both files to update `src/lantern/resources/js/lib/algolia.min.js` (`algoliasearch` first)

#### Bundled Scalar JS dependency

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

- check the latest version from https://www.npmjs.com/package/@scalar/api-reference
  - get minified browser build using: `https://cdn.jsdelivr.net/npm/@scalar/api-reference@{VERSION}`
  - replacing `{VERSION}`, e.g. `@scalar/api-reference@1.40.9`
- update `src/lantern/resources/js/lib/scalar.min.js`

#### Bundled Sentry JS dependency

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

- check the latest version from https://docs.sentry.io/platforms/javascript/install/loader/#cdn
  - get the `bundle.feedback.<modifiers>.js` script using `https://browser.sentry-cdn.com/{VERSION}/bundle.feedback.min.js`
  - replacing `{VERSION}`, e.g. `browser.sentry-cdn.com/10.34.0/bundle`
- update `src/lantern/resources/js/lib/sentry.min.js`

## Linting

### Ty

[Ty](https://docs.astral.sh/ty/) is used for static type checking in main application Python files (not tests, etc.).
Default options are used. Type checks are run automatically in [Continuous Integration](#continuous-integration) and
via [Prek](#prek).

<!-- pyml disable md028 -->
> [!NOTE]
> Effort SHOULD be made to fix typing issues, unless this would require significant changes for limited benefit, judged
> on a case-by-case and pragmatic basis. Known false positive findings MAY be ignored, inline or via `pyproject.toml`.

> [!TIP]
> To check types manually run the `types` [Development Task](#development-tasks).
<!-- pyml enable md028 -->

### Ruff

[Ruff](https://docs.astral.sh/ruff/) is used to lint and format Python files. Specific checks and config options are
set in [`pyproject.toml`](/pyproject.toml). Linting checks are run automatically in
[Continuous Integration](#continuous-integration) and via [Prek](#prek).

<!-- pyml disable md028 -->
> [!NOTE]
> Effort SHOULD be made to fix linting issues, unless this would require significant changes for limited benefit, or rules
> are judged to offer limited benefit, are unworkable or unable, and/or cause negative consequences. Findings MAY be
> ignored either inline or via `pyproject.toml` as appropriate.

> [!TIP]
> To check linting manually run the `lint` [Development Task](#development-tasks), for formatting run the `format` task.
<!-- pyml enable md028 -->

### Static security analysis

[Ruff](#ruff) is configured to run [Bandit](https://github.com/PyCQA/bandit), a static analysis tool for Python.

> [!WARNING]
> As with all security tools, Bandit is an aid for spotting common mistakes, not a guarantee of secure code.
> In particular this tool can't check for issues that are only detectable when running code.

### Markdown

[PyMarkdown](https://pymarkdown.readthedocs.io/en/latest/) is used to lint Markdown files. Specific checks and config
options are set in [`pyproject.toml`](/pyproject.toml). Linting checks are run automatically in
[Continuous Integration](#continuous-integration) and via [Prek](#prek).

> [!TIP]
> To check linting manually run the `markdown` [Development Task](#development-tasks).

Wide tables will fail rule `MD013` (max line length). Wrap such tables with pragma disable/enable exceptions:

```markdown
<!-- pyml disable md013 -->
| Header | Header |
|--------|--------|
| Value  | Value  |
<!-- pyml enable md013 -->
```

Stacked admonitions will fail rule `MD028` (blank lines in blockquote) as it's ambiguous whether a new blockquote has
started where another element isn't in between. Wrap such instances with pragma disable/enable exceptions:

```markdown
<!-- pyml disable md028 -->
> [!NOTE]
> ...

> [!NOTE]
> ...
<!-- pyml enable md028 -->
```

### Editorconfig

For consistency, it's strongly recommended to configure your IDE or other editor to use the
[EditorConfig](https://editorconfig.org/) settings defined in `.editorconfig`.

### Prek

A [Prek](https://prek.j178.dev) git pre-commit hook is configured in `prek.toml`.

To update configured hooks:

```shell
% prek update --cooldown-days 7
```

> [!TIP]
> To run Prek checks against all files manually, run the `prek` [Development Task](#development-tasks).

## Testing

### Pytest

[pytest](https://docs.pytest.org) with a number of plugins is used for testing the application. Config options are set
in `pyproject.toml`. Tests are grouped into three test suites:

- main: mostly unit tests, defined in the `tests` package
- slow: mostly end-to-end tests, defined in the `tests_slow` package
- search: see [Search Tests](#search-tests) defined in the `tests_search` package

> [!NOTE]
> Tests are usually run in parallel using [`pytest-xdist`](#pytest-xdist).
>
> To avoid issues with [HTTP recording](#pytest-recording), parallel processing *within* code under test is disabled
> by setting the `PARALLEL_JOBS` [config option](#pytest-env).

The *main* and *slow* test suites are run automatically in [Continuous Integration](#continuous-integration).

<!-- pyml disable md028 -->
> [!TIP]
> To run tests manually, run the `test`, `test-slow` or `test-search` [Development Tasks](#development-tasks).

> [!TIP]
> To run a specific test:
>
> ```shell
> % uv run pytest tests/path/to/test_module.py::<class>.<method>
> % uv run pytest tests_slow/path/to/test_module.py::<class>.<method>
> % uv run pytest tests_search/path/to/test_module.py::<class>.<method>
> ```
<!-- pyml enable md028 -->

### Pytest fast fail

> [!TIP]
> If a tests fail with a `NotImplementedError` exception run the `test-reset` [Development Task](#development-tasks).

This occurs where:

- a test fails and the failed test is then renamed or parameterised options changed
- the reference to the previously failed test has been cached to enable the `--failed-first` runtime option
- the cached reference no longer exists triggering an error which isn't handled by the `pytest-random-order` plugin

Running this task clears Pytest's cache and re-runs all tests, skipping the `--failed-first` option.

### Pytest fixtures

Fixtures MUST be defined in `tests.conftest`, prefixed with a `fx_` or `fx_lib_` (if related to a
[Library](/docs/libraries.md)) for easy identification within tests.

> [!NOTE]
> This also applies to fixtures used in slow tests, which import all fixtures from the main suite automatically.

### Pytest-cov test coverage

[`pytest-cov`](https://pypi.org/project/pytest-cov/) checks test coverage in the main test suite. We aim for 100%
coverage unless there is a good justification for an exemption using:

- `# pragma: no cover` - for general exemptions
- `# pragma: no branch` - where a conditional branch can never be called

[Continuous Integration](#continuous-integration) will check coverage automatically for applicable tests.

<!-- pyml disable md028 -->
> [!TIP]
> To check coverage manually run the `test-cov` [Development Task](#development-tasks).

> [!TIP]
> To check coverage for a specific module locally:
>
> ```shell
> % uv run pytest --cov=lantern.some.module --cov-report=html tests/lantern_tests/some/module
> ```
<!-- pyml enable md028 -->

Where tests are added only to ensure coverage, use the `cov` [mark](https://docs.pytest.org/en/7.1.x/how-to/mark.html),
e.g:

```python
import pytest


@pytest.mark.cov()
def test_foo():
    assert "foo" == "foo"
```

### Pytest-xdist

[pytest-xdist](https://pytest-xdist.readthedocs.io) is used to run tests in parallel.

> [!NOTE]
> Tests that rely on the `fx_exporter_static_server` fixture (such as [Playwright tests](#playwright-tests)) need to
> run on the same worker using the same xdist group (e.g. `@pytest.mark.xdist_group("e2e")`).

### Pytest-env

[pytest-env](https://pypi.org/project/pytest-env/) sets environment variables used by the [Config](/docs/config.md)
class to fake values when testing. Values are configured in the `[tool.pytest_env]` section of `pyproject.toml`.

### Pytest-recording

[pytest-recording](https://github.com/kiwicom/pytest-recording) is used to mock HTTP calls to provider APIs (ensuring
known values are used in tests).

> [!CAUTION]
> Review recorded responses to check for any sensitive information.

To update a specific test:

```text
% uv run pytest --record-mode=once tests/path/to/test_module.py::<class>::<method>
# E.g.
% uv run pytest --record-mode=once tests/lantern_tests/stores/test_gitlab_store.py::TestGitLabLocalCache::test_fetch_file_commits
```

To incrementally build up a set of related tests (including parameterised tests) use the `new_episodes` recording mode:

```text
% uv run pytest --record-mode=new_episodes tests/path/to/test_module.py::<class>::<method>
```

### Pytest-httpserver

[pytest-httpserver](https://pytest-httpserver.readthedocs.io/) is used to test HTTP requests and responses,
specifically to verify webhook handling in the
[Non-Interactive Publishing Workflow](/docs/contrib.md#non-interactive-publishing-workflow).

### Static site template tests

Pytest parameterised tests with [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/) are used to
check expected content is returned for each variant of [Static Site Templates](/docs/site.md#item-templates), e.g. with
and without an optional property.

### Playwright tests

[Playwright](https://playwright.dev/) is used to verify the behaviour of dynamic JavaScript content, such as switching
tabs in items and opening/closing the feedback widget. Playwright tests are part of the slow test suite.

To run a specific test file with visible output:

```shell
% uv run pytest --headed tests_slow/browser/test_item.py
```

Playwright require a real website to test against, which is provided by the `fx_exporter_static_server` fixture. This
hosts a local [Static Site](/docs/architecture.md#sites) served from a temporary directory using Python's simple HTTP
server. The site contains all [Test Records](#test-records).

<!-- pyml disable md028 -->
> [!NOTE]
> This local server cannot be used directly in CI. Instead, a Python simple server serving a known (initially empty)
> path in the build directory is started before Pytest runs. The `fx_exporter_static_server` fixture detects the CI
> environment and copies the static site build to this path, giving an equivalent outcome.

> [!NOTE]
> Make sure Playwright tests use the `e2e` xdist group (i.e. `@pytest.mark.xdist_group("e2e")`) to avoid test failures.
<!-- pyml enable md028 -->

### Search tests

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

A separate test suite is used to verify the behaviour of the Algolia based [Site Search](/docs/site.md#search).

Tests are run via Pytest against the live search index in `tests_search.test_live`, with additional configuration to
use the same [Config](/docs/config.md#site-templates-config-options) options as the generated site.

<!-- pyml disable md028 -->
> [!NOTE]
> These tests are intended to verify basic functionality and the search index configuration - they are not exhaustive.

> [!NOTE]
> These tests are not run within [Continuous Integration](#continuous-integration).
<!-- pyml enable md028 -->

### Test catalogue

`tests.resources.catalogues.fake_catalogue.FakeCatalogue`

To aid in debugging and testing, a simple [Catalogue](/docs/architecture.md#catalogues) is provided using a
[Test Records Store](#test-records-store), exporting to a local directory using 'preview' template watermarking.

> [!TIP]
> The fake catalogue is intended for use by the `tests.scripts.build_fake_cat` wrapping script, which is exposed as the
> `build-test-records` [Development Task](#development-tasks).

The fake catalogue supports [Trusted Publishing](/docs/architecture.md#trusted-publishing) by generating a parallel
output with an `-trusted` suffix (conventionally `./export` and `./export-trusted`). To replicate how reverse proxying
is used in real [Hosting](/docs/infrastructure.md#hosting), a symlink is generated to allow files under `items/` from
trusted output to be available as `-/items/` within untrusted output.

I.e. A file `./export-trusted/items/x/index.html` can also be accessed as `./export/-/items/x/index.html`.

This allows the untrusted output to act as a single document root for the [Development Server](#development-web-server),
which includes HTTP basic auth support for accessing trusted content.

### Test records

`tests.resources.records`

To aid in debugging and testing, a set of fake records are included for:

- example collections and products with only minimal properties set
- example collections and products with all optional properties set
- examples of other item types to test general handling, and with relevant properties to test specific functionality
- example items to test supported formatting options in free-text properties
- example items to test supported distribution and check types
- example items for each supported licence
- example items for each supported access permissions preset
- examples of special items, such as physical maps

These records are used within tests but CAN and SHOULD also be used when developing [Templates](/docs/site.md#templates).

> [!NOTE]
> Non-open access records do not include open access metadata permissions, which is misleading as the catalogue does
not enforce metadata access permissions meaning they'll always evaluate to open access (unrestricted).
>
> I.e. Records may indicate metadata access permissions are closed, but they aren't in reality.

#### Test records store

`tests.resources.stores.fake_records_store.FakeRecordsStore`

An in-memory [Store](/docs/architecture.md#stores) is provided to load these records for use with
[Exporters](/docs/architecture.md#exporters).

#### Test records signing keys

Test keys from the [BAS Metadata Library](https://github.com/antarctica/metadata-library/blob/main/docs/dev.md#test-keys)
are used for signing and encrypting [Administration Metadata](/docs/models.md#item-administration-metadata) within
test records.

An additional `X_ADMIN_METADATA_SIGNING_KEY_PRIVATE` environment variable is set to load the private signing key for
signing admin metadata instances.

> [!TIP]
> In [Development Tasks](#development-tasks), the `tasks._config.ExtraConfig` class includes a `ADMIN_METADATA_KEYS_RW`
> property returning an `AdministrationKeys` instance with this key loaded.

#### Adding new test records

1. create new `tests/resources/records/item_cat_*.py` file or clone from minimal examples
   - records MUST use a unique `file_identifier`
   - the `tests.resources.records.utils.make_record()` method SHOULD be used as a base (properties can be unset later)
1. include the file identifier in the `tests.resources.records.item_cat_collection_all.collection_members` list
1. include the file identifier in the `tests.resources.records.utils.relate_records` method
1. include the record in the `resources.stores.fake_records_store.FakeRecordsStore._fake_records()` method

If adding a [New Item Type](#adding-catalogue-item-types), you SHOULD create a minimum (`_min`) and full (`_all`) test
record.

> [!TIP]
> Run the `build-test-records` [Development Task](#development-tasks) to export a static site using these records.
>
> Run the `serve` task to host an exported static site, with real or test records, locally.

### Test artefacts

`test.resources.artefacts`

To aid in testing, a set of sample files are included for formats supported by catalogue item
[Distribution Options](/docs/models.md#catalogue-item-supported-distribution-options) and
[MAGIC Resource Distribution](/docs/libraries.md#supported-file-formats) library artefacts.

These files are used within tests but CAN be used for other purposes within the
[Development Web Server](#development-web-server), under `/.sample-artefacts`.

> [!NOTE]
> These sample files are based on the same simple point dataset, encoded in the relevant file format where possible.
> I.e. the sample GeoJSON and GEOTIFF files represent the same dataset (despite being a mix of vector and raster files).

### Test stores

#### Test GitLab local cache

To aid in debugging and testing a [GitLab local cache](/docs/stores.md#gitlab-cached-store), a backing SQLite database
representing a minimally populated cache is available from `tests/resources/stores/gitlab_cache/cache.db`.

This database is populated independently of the `GitLabLocalCache`'s implementation, but uses an aligned structure.
It contains a single record, with a simplified file identifier and Git commit ID.

> [!TIP]
> Run the `build-test-cache` [Development Task](#development-tasks) to recreate the test cache database.

### Continuous Integration

All commits will trigger Continuous Integration using GitLab's CI/CD platform, configured in `.gitlab-ci.yml`.
