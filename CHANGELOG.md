# Lantern - Change log

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](http://semver.org/spec/v2.0.0.html).

Wherever possible, a reference to an issue in the project issue tracker should be included to give additional context.

> [!NOTE]
> In May 2026 and in version 0.14.0, this project was merged with its predecessor, the
> [ADD Metadata Toolbox 🛡️](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/) by pre-pending commits,
> change log entries and releases.
>
> Existing Lantern releases (from 0.1.0 to 0.6.1) have been re-allocated starting from 0.8.0, in this change log, git
> tags and Python packages.

<!--suppress MarkdownUnresolvedLinkLabel -->
<!-- pyml disable no-duplicate-heading,no-duplicate-header -->

## [Unreleased]

### Added

* 'AIR-UNIT-TEAM' and 'FOM-TEAM' well known access permissions presets
* Support for access permissions combinations
* `esri-thumbnail` development task to report details about a current ArcGIS item thumbnail
* Usage instructions for setting ArcGIS item thumbnails from a record
* Usage instructions for updating underlying records managed via a non-interactive publishing workflow
* Instructions for installing project as a Python dependency in other projects
* Optional geometry precision selection when fetching feature services as GeoJSON in ArcGIS distribution client
* Remove artefact method in MAGIC resource distribution SharePoint client
* Option to use custom titles and descriptions in ArcGIS distribution options to give additional context
* Supporting Markdown formatting in distribution option titles and descriptions
* Option to restrict rendering block elements (headings, tables, etc.) using the Markdown to HTML base item utility
* Option to avoid record cache when using non-interactive publishing workflow
* Initial and minimal support for file artefacts from Ramadda
* `ramadda-record` development task for adding distribution options to a record for files in a Ramadda entry
* Additional context included in non-interactive publishing webhook payloads (base URL, environment, optional logs URL)
* MAGIC distribution SharePoint client can create folders at any depth rather than only at the document library root
* MAGIC distribution SharePoint client can upload files directly without needing an Artefact wrapper
* Non-interactive publishing workflow entrypoint returns an `Outputs` dataclass for use with logging systems

### Fixed

* Missing equality method in MAGIC distribution Artefacts base class based on artefact ID

### Changed

* Improving `esri-item` development task to better handle public permissions
* Preventing block elements rendering in base item titles, summaries and citations and item summary titles and purpose
* Allowing file artefact formats to be determined from a file extension alone when a strict checking mode is disabled
* Improving guidance on using webhooks in non-interactive publishing workflows
* Refactoring SharePoint client into `SharePointClient` base and specific `MagicResourceDistributionClient` classes

## [0.16.1] - 2026-11-18

### Added

* ArcGIS item comparison, sync and ownership transfer methods to MAGIC Distribution library ArcGIS client

### Fixed

* logger name inconsistencies within contrib modules
* logger level falling back to 0 (debug) within site workers where app logger level was not explicitly set

## [0.16.0] - 2026-11-17

### Changed [BREAKING!]

* `contrib.deployment_updates` renamed to `contrib.post_deployment_updates` for clarity
* Switching from Pre-Commit to Prek for git pre-commit runner
* `LANTERN_CHECKS_MAGIC_PRODUCTS_TENANT_ID` config option renamed to `LANTERN_CHECKS_MAGIC_RESOURCES_TENANT_ID`
* `LANTERN_CHECKS_MAGIC_PRODUCTS_CLIENT_ID` config option renamed to `LANTERN_CHECKS_MAGIC_RESOURCES_CLIENT_ID`
* `LANTERN_CHECKS_MAGIC_PRODUCTS_CLIENT_SECRET` config option renamed to `LANTERN_CHECKS_MAGIC_RESOURCES_CLIENT_SECRET`
* `LANTERN_CHECKS_MAGIC_PRODUCTS_CLIENT_SECRET_ID` config option renamed to `LANTERN_CHECKS_MAGIC_RESOURCES_CLIENT_SECRET_ID`
* `LANTERN_CHECKS_MAGIC_PRODUCTS_CLIENT_SECRET_EXP` config option renamed to `LANTERN_CHECKS_MAGIC_RESOURCES_CLIENT_SECRET_EXP`
* Downgrading package from Python 3.14 to 3.12 (for compatibility with BAS IT)

### Removed [BREAKING!]

* Construction partner CDE (Common Data Environment) distribution options
* `HTTPBearerTokenAuth` auth class for Requests (no longer used)
* `DistributionMaker` utility, replaced by more robust `ArtefactFormat` and `Artefact` classes

### Added

* `AGENTS.md` file to provide concise context and structure to LLM tools
* Shared helper for OpenGraph and Schema.org metadata fields to reduce repetition
* Microsoft distributor contact metadata preset
* Library for MAGIC Resource Distribution service for depositing supported file artefacts to SharePoint Online
* Sample files for formats supported by MAGIC Resource Distribution and Catalogue item distribution options
* `check-artefacts` and `deposit-artefacts` development tasks
* Conformance information for MAGIC metadata profiles and constraint frameworks
* Initial data publishing workflow for Rothera station orthomosaics via a development task
* `make_bas_role` contacts preset in BAS Metadata Library lib for non-MAGIC BAS contacts
* `upload-thumbnail` development task to downsample and upload thumbnails to the BAS CDN
* `deprecate-record` to mark a record as deprecated without a replacement
* Initial, internal, support for file checksums within distribution options
* Updated Python dependencies x3
* Updated Algolia, Scalar and Sentry vendored JS dependencies
* `search-configure` development task
* Dedicated search test suite to consistently check expected functionality and index settings
* 'MAGIC' Team well known access permissions preset
* `ensure()` and `without()` utility methods for resource and metadata constraints in metadata library lib
* Initial support for ArcGIS service as artefacts
* `retire-record` development task to mark a record as retired and unavailable
* `append-collections` development task to include records in parent collects and update extents
* `get()` utility method for extents and identifiers in metadata library lib
* `set()` utility method for extents in metadata library lib

### Fixed

* Recreating Jinja environments for each Output, which prevents recompilation of templates giving > 80% speedup
* Avoiding building items twice per catalogue item Output
* Caching catalogue item properties, avoiding duplicate related record lookups when processing aggregations
* `StoreCountUnsupportedError` for stores that cannot count records efficiently
* `LocalExporter` setting permissions repeatedly for common parent directories
* Preventing Site instances reusing the wrong store singletons in parallel workers via a singleton key
* Incorrect BAS-STAFF access constraint metadata preset restriction code
* `zap-records` development task not preserving usage constraints
* Relaxing types for temporal extent preset in BAS Metadata Library lib
* Wrong logger used in some dev tasks
* Ensuring record changes from `zap-records` development tasks validate
* Styling to ensure visual separation between consecutive admonition elements
* Refactored ArcGIS web map and web scene distribution options
* Additional filtering methods for distribution options, identifiers and aggregations in BAS Metadata Library lib
* PDC contact preset in BAS Metadata Library lib
* URL used for 404 handler check corrected to use a reverse proxied value
* Return type for `Record.loads` preventing subclassing
* Replaced inline references in docs to avoid interpretation as link references (`[1]` -> `{1}`)
* Formatted publication date including revision date(time) where available in item page summaries

### Changed

* Refactoring preparing Stores for parallel processing within a Site for better layering
* Refactoring default thumbnails in item summaries from base64 strings to static site files
* Replacing record type checks in `ItemCatalogue` with a type annotation enforced via type checking
* Refactoring determining metadata and resource access permissions based on MAGIC Access Permissions Framework
* Terraform IaC configuration moved to MAGIC Terraform project
* `SiteEntry` added as a `SiteContent` parent class for situations where actual content isn't needed
* `GitLabLocalCache._ensure_exists` refactored and simplified to use a `GitLabCachePolicy` class
* Refactoring checks to use `access_url` where a transformed version of the canonical is needed (presigned, etc.)
* Refactoring checks for MAGIC Resource Distribution hosted files to use SharePoint client
* Refactoring BAS (un)trusted sub-catalogues to not inherit from `BaseCatalogue` to avoid poor fit
* Refactoring `Site` to use a record access protocol, decoupling from using a `Store` directly
* Updating copyright policy to reflect item metadata licences
* Improving `zap-records` to stage artefacts for deposit where using legacy hosting
* Improving `supersede-record` to optionally move aliases from old to new record
* Refactoring SharePoint permission logic into SharePoint lib
* Refactoring MAGIC SharePoint and ArcGIS libraries into a MAGIC Distribution library
* Using Pixi to create a Python 3.6 environment for Ansible deployments in CI/CD

### Removed

* 'access' property from catalogue item page summary grid
* schemathesis OpenAPI tests, which proved too unreliable (and arguably not yet a suitable fit)
* Initial data publishing workflow for Rothera station orthomosaics

## [0.15.2] - 2026-08-17

### Fixed

* Including additional outputs to ensure styles and scripts are updated after a release (inc. resources themselves!)
* Record library class incorrectly requiring hierarchy_level

## [0.15.1] - 2026-08-14

### Added

* `deployment_updates` contrib module for use in Ansible post deployment tasks

### Fixed

* Ansible ping targets in CI/CD
* CloudFront invalidation logic where site only outputs are selected

### Changed

* disabling caching for health check site content

## [0.15.0] - 2026-08-14 [!BREAKING]

### Changed [!BREAKING]

* `SITE_UNTRUSTED_S3_ACCESS_ID` config option renamed to `SITE_UNTRUSTED_S3_ACCESS_ID`
* `SITE_UNTRUSTED_S3_ACCESS_SECRET` config option renamed to `SITE_UNTRUSTED_AWS_ACCESS_SECRET`
* `SITE_UNTRUSTED_S3_ACCESS_SECRET_SAFE` config option renamed to `SITE_UNTRUSTED_AWS_ACCESS_SECRET_SAFE`
* `TEMPLATES_ITEM_CONTACT_TURNSTILE_KEY` config option renamed to `TEMPLATES_TURNSTILE_KEY`
* Upgrading package from Python 3.11 to 3.14

### Added

* Related projects README section
* Hard-coded config option for AWS region (`SITE_UNTRUSTED_AWS_REGION`, EU West 1)
* AWS CloudFront exporter for invalidating cached content in the live site
* Initial Algolia model, store and BAS repository integration for site search
* Initial and experimental site search (under `/search`)
* Initial and experimental homepage (under `/home`)
* Roadmap guide
* `.well-known/seucrity.txt` endpoint
* `robots.txt` endpoint
* Experimental page common macro
* 're-run task as' logic for development tasks that support `--force` option
* Significant improvements to Esri item sync (inc. thumbnail support, MAGIC Products licence, etc.)
* GeoTIFF distribution options
* Updated app dependencies
* Development task to rebuild the Algolia search index
* Guided branch selection in select development task
* ArcGIS scene layer and web map distribution options
* Relationships between items presenting maps and their layers
* Basic print styles
* `SECURITY.md` file for reporting security vulnerabilities
* Scheduled CI pipeline to run Python vulnerability checks periodically
* Site checks for trusted content
* Flag to exclude content items from cached, S3 backed, CloudFront destinations using an object cache control header
* 'Live' items for information updated in near real time (multiple times per hour)
* Usage instructions for removing records as a last resort
* Site checks for MAGIC Distribution Service hosted content
* Azure Entra app registration for accessing MAGIC Distribution Service hosted content
* Documentation on the various tokens used for infrastructure components and Entra client secret rotation
* Overview diagrams for site monitoring and checks
* Untrusted HTTPS support within `serve` development task
* HTTP basic auth support within `serve` development task for OpenAPI testing
* Redirects CSV Output, for use within `serve` development task for OpenAPI testing
* 'preview' site environment for item previews

### Fixed

* Disabling parallelisation for individual tests to avoid workers overhead
* Relaxing URL comparison in embedded maps e2e test
* Incorrect logger called in tasks common setup
* Incorrectly adding multiple stream handlers to the application logger
* MAGIC base record preset not producing records valid against discovery profile
* Missing requirements needed for using MAGIC base record preset to produce records valid against discovery profile
* Updating header colour in item enquires flow to match updated site design
* Correcting reverse proxying prefixes in setup documentation
* Missing validation for CloudFront distribution ID in config and CloudFront exporter
* Endpoint for accessing restricted ArcGIS distribution options
* Missing favicon in site image assets (in addition to site root)
* Interactive publishing workflows when using a local development environment
* Adding AWS S3 lifecycle rules to remove old versions of objects in the live site bucket
* Using temporary path for GitLab store cache within tests
* Link to data in scheduled checks HTML report
* Invalidations for auto-indexes
* Making Sentry, Plausible and Turnstile optional in templates for item previews

### Changed

* Switching to builtin pytest `tmp_path` fixture to simplify tests
* Refactoring live site cache invalidation to automatically apply to any generated output
* Refactoring `ItemBase` into `ItemCore` with `ItemBase` and `ItemSummaryBase` subclasses
* Refactoring `ItemCatalogueSummary` to derive from `ItemSummaryBase` rather than `ItemBase`
* Updating project documentation
* Updating project OpenAPI definition
* Updating `uv` version
* Switching to official `ty` pre-commit hook
* Changing to product hierarchy level in test fixtures
* Iterating site header to include search and other refinements
* Whitespace issues with Jinja macros
* Improving local development documentation
* Splitting tests into main and slow suites, with separate development tasks and CI jobs
* Replacing resource scripts for the non-interactive workflow and scheduled checks with contrib modules
* Adding extra ruff rules (`BLE`, `COM`, `FURB`, `INT`, `ISC`, `G`, `LOG`, `PERF`, `PIE`, `PL`, `PYL`, `TC`, `TID`, `YTT`)
* Aligning tokens management for services managed by IaC

### Removed

* Unused empty bucket S3 exporter method

## [0.14.0] - 2026-05-25

### Changed [!BREAKING]

* Grafting ADD Metadata Toolbox commits to give combined history
* Prepending ADD Metadata Toolbox change log entries and releases, advancing Lantern releases accordingly

### Added

* Testing watermark added to test site env HTML outputs

### Changed

* App logger renamed from `app` to `lantern`

## [0.13.1] - 2026-05-24

### Fixed

* DOI redirect checks

## [0.13.0] - 2026-05-24

### Added [!BREAKING]

* Catalogue record validation rule blocking 'data.bas.ac.uk' as a namespace in identifiers (too ambiguous)

### Changed [!BREAKING]

* `AWS_S3_BUCKET` config option split into `SITE_UNTRUSTED_S3_BUCKET_TESTING` and `SITE_UNTRUSTED_S3_BUCKET_LIVE`
* `AWS_ACCESS_ID` config option renamed to `SITE_UNTRUSTED_S3_ACCESS_ID`
* `AWS_ACCESS_SECRET` config option renamed to `SITE_UNTRUSTED_S3_ACCESS_SECRET`
* `BASE_URL` config option split into `BASE_URL_LIVE` and `BASE_URL_TESTING`
* `TRUSTED_UPLOAD_HOST` config option renamed to `SITE_TRUSTED_RSYNC_HOST`
* `TRUSTED_UPLOAD_PATH` config option split into `SITE_TRUSTED_RSYNC_BASE_PATH_TESTING` and
  `SITE_TRUSTED_RSYNC_BASE_PATH_LIVE`
* Catalogue and alias namespace changed from `data.bas.ac.uk` to `lantern.data.bas.ac.uk` to avoid conflicts
* Removing `VERIFY_SAN_PROXY_ENDPOINT` and `VERIFY_SHAREPOINT_PROXY_ENDPOINT` config options
* `STORE_GITLAB_BRANCH` config option renamed to `STORE_GITLAB_DEFAULT_BRANCH`
* Site-meta object no longer accepts a GitLab store directly to set `build_repo_ref` (set directly instead)

### Removed [!BREAKING]

* `EXPORT_PATH` config option retired

### Added

* `DomainConsisties` container element for managing domain consistency data quality elements
* `Distributions` container element for managing distribution option elements
* `ensures()` util methods for contacts, identifiers, domain conformance and distribution elements to prevent duplicates
* Open-access MAGIC base record preset
* Second records workflow development task (`workflow-live`) to complete the interactive publishing workflow
* `esri-item` development task for applying catalogue resource information to an Esri ArcGIS Online item
* `ItemArcGis` model derived from the Assets Tracking Service
* 'strip empty strings' option in clean dict/list utils
* Map ordering guide
* Terraform format linting in CI
* `site-invalidate`, `thumbnail-invalidate`, `invalidate-records` development tasks for invalidating CloudFront cache
* `lantern.site` class, replacing `lantern.exporters.site.SiteExporter` and `lantern.exporters.records`
* `lantern.verification` class, replacing `lantern.exporters.verification.VerificationExporter`
* `lantern.output` classes created from previous exporters (site index/pages/api/health/resources, records WAF,
  public website search items, ISO JSON/XML/HTML records)
* `lantern.export` classes extracted from previous exporters and utils (local/Rsync/S3)
* `SiteContent` and `SiteRedirect` site models for passing site content between Output and Exporter classes
* `Catalogue` high level coordinating class combining a Repository and Site class to manage records and content
* CloudFront invalidation support added to live records workflow
* Aria hidden role for icons
* Aria roles for item tabs, with minimal JavaScript to support keyboard navigation between tabs
* `gitlab-record` development task for setting GitLab issues in records
* Records upgrade development task (2026-04) and usage/developer documentation
* Parallel tests using `pytest-xdist`
* Site environment (live/testing) included in site meta for use in templates
* `Repository` high level coordinating class combining and abstracting Stores classes
* Error handler for Turnstile to handle/ignore client side errors
* Construction partner CDE (Common Data Environment) distribution options
* `supersede-record` development task for marking a record as superseding another record
* Record presets for alias identifiers and constraints
* Record distribution option presets and utilities, upstreamed from ODS automated records
* Item edition shown in additional information tab where present

### Fixed

* Inconsistencies with supporting optional admin metadata
* Test group dependencies not being included vulnerabilities app task
* Configuration for local stack GitLab enabled project features and SMTP STARTTLS
* UI padding for box type alerts
* Preventing error syncing a record against an ArcGIS item with shared group permissions (by refusing)
* Using `markupsafe` over simplistic local method to strip tags from title elements in catalogue items
* Handling CloudFront invalidation wildcard path limit by invalidating the whole distribution
* Parent collections are shown in item page summaries for all hierarchy levels

### Changed

* Improving release issue template to include post-deployment resources clean-up
* Improving MAGIC base record preset
* Refactoring test records to use base record presets
* Updating project logo to AI placeholder
* Records publishing workflow updated to use merge request reviewer approvals
* Updated documentation diagrams
* Exporter classes refactored into Output classes, refactored Exporters and top-level Site and Verification classes
* Refactoring task timing decorator from development tasks into utils with tests
* Test static site fixtures changed to session scope for better performance
* Refactoring development tasks to use catalogue classes and associated changes
* Improving documentation and updating diagrams to new and refactored concepts and classes
* Renaming `footer_nav_items` to `secondary_nav_items` for consistency and documenting
* Updated documentation
* Refactoring site templates to reduce repetition and improve consistency
* Updating styles to reflect BAS Style Kit 2025 and new public website
* Improvements to responsive design in templates
* Improvements to accessibility in templates
* Refactoring config class to use environs validation consistently
* Refactoring ISO HTML output to avoid loading XSLT on each use
* Refactoring relevant parts of previous records upgrade development task into Zap ⚡️ development task
* Overhauled site verification into simplified and better integrated site checks
* Replacing Safety with `uv audit` for dependency vulnerability checking
* Refactoring development tasks to use more (but not fully) consisting arguments processing and prompting
* Switching from beautiful soup prettifier to rust based HTML minifier

### Removed

* Checks for SharePoint distribution items, until a new implementation is available
* Checks for distribution items within item pages, as the catalogue is now more robust
* `cache-init` development task

## [0.12.0] - 2026-02-27 [!BREAKING]

### Changed [!BREAKING]

* `ItemBase.abstract*` methods changed to `ItemBase.description*` (impacts externally maintained item subclasses)
* `PLAUSIBLE_DOMAIN` config option renamed to `PLAUSIBLE_ID`

### Added

* 'record-clone' task for minimally cloning an existing record
* 'build-cache' Development task for minimally initialising a GitLab records cache
* Support for configuring the GitLab store branch name
* Branch-based changesets in interactive publishing workflow
* v2 MAGIC discovery profile
* Initiative records as 'project' items
* Container and resource 'super types' to handle similar item types more easily
* SAN based distribution options (skipped during verification)
* Support for running GitLab instance locally in development environments
* Additional validation for MAGIC Discovery profile Req. 06 (released date presence)
* Setup documentation for Plausible
* Store frozen (read-only) mode for publishing workflows
* OpenAPI definition and Scalar based interactive documentation for static site
* Reverse engineered JSON schema for site verification report data (for use in OpenAPI definition)
* Reverse engineered JSON schema for public website search items data (for use in OpenAPI definition)
* Supplemental icon audit and development task
* Icon added to back to top footer link
* Pickling support for administrative metadata keys
* Pickling support for GitLab store cache
* Static health check endpoint
* Sized support for stores to get number of records a store contains
* Additional footer navigation links
* 'admin-record' development task for viewing administrative metadata for a record
* Custom Sentry user feedback widget
* Infrastructure as Code using OpenTofu
* Automatic publishing of trusted content for administrative metadata
* Infrastructure, hosting and site dependencies documentation diagrams
* Branch-based changesets in non-interactive publishing workflow
* Basic web hooks support in the non-interactive publishing workflow
* S3 bucket versioning enabled on production/live site
* Metadata maintenance element support
* 'mapProduct' and 'webMapProduct' item types support
* Item type icons in internal index template
* 'preview-records' development task for previewing records as HTML catalogue items without publishing
* 'keys-check' troubleshooting development task to verify administration metadata keys work
* Importing non-interactive publishing workflow Python script from Ansible
* Importing site verification Python script from Ansible
* 'upgrade-records' development task for upgrading records to new MAGIC profiles and other bulk improvements
* list of supported distribution option types in documentation
* 'esri-record' development task for including distribution options based on an Esri ArcGIS Online item

### Fixed

* Correcting dates in legal policy change logs
* Records repository bootstrap development task includes missing XML record files
* Disabling lineage statement in container item types
* Missing datestamp update in the clone record development task
* Correcting names for `STORE_GITLAB_CACHE_PATH`, `STORE_GITLAB_ENDPOINT` and `STORE_GITLAB_PROJECT_ID` config options
* Missing Open Graph and Schema.org metadata for static site pages
* Read-only database error when purging a GitLab local cache due to a stale connection
* Missing content-types for S3 uploaded files (in relation to `X-Content-Type-Options=nosniff`)
* Preventing non-interactive publishing workflow from clobbering global exporters output in partial builds
* Record models containing citations without contacts (projection authorities and domain consistency specifications)
* Optional properties included in minimal test records
* Missing GitLab PAT rotation in IaC and instructions for applying changes to Ansible and Power Automate

### Changed

* Upgrading to BAS Embedded Maps Service v0.3.0 with BAS Style Kit v1 theme
* Upgrading to latest linting and UV versions
* Supporting command line arguments in selecting records development task
* Supporting additional identifier formats in selecting records development task
* Refactoring record related development tasks to use common functions via (`tasks._record_utils` module)
* Refactoring and improving interactive publishing workflow
* Switching to dedicated GitLab bot user for GitLab Store and record publishing workflow (to post comments across projects)
* Including GitLab endpoint/instance in determining GitLab local cache validity (in addition to branch/ref)
* Splitting GitLab store and local cache into separate modules and stores (`GitLabStore` and `GitLabCachedStore`)
* Simplifying Store's to remove local subsets and `populate()` methods
* Using SQLite for GitLab store local cache for flexibility and performance
* Improving, simplified and streamlining exporters
* Using typing protocols for Store select methods to avoid duplicate inline type definitions
* Reorganising exporter utility methods
* Refactoring inline JavaScript in templates into standalone files
* Refactored CSS build process consistency with new 'js' process, inc. renaming 'tailwind' development task to 'css'
* Extracted Open Graph and Schema.org link preview metadata logic out of catalogue items into site data classes
* Minor page performance improvements
* Splitting 'base' layout into 'base' and 'main' layouts to allow full-width content
* Refactored HTML redirect page generation into utils module for sharing across exporters
* Switching to Font Awesome 7 hosted kit
* Refactored OGL symbol into a custom Font Awesome icon
* Refactored records exporter to prevent un/re-loading admin metadata keys and creating new stores per parallel worker
* Improving development tasks
* Replaced native Sentry user feedback widget with custom implementation for better consistency
* Vendored Sentry SDK to minimise external dependencies
* Recreating AWS static site infrastructure within this project to use AWS static site Terraform module
* Importing GitLab records project and bot user under Infrastructure as Code
* Importing Cloudflare Turnstile config under Infrastructure as Code
* Importing Sentry project under Infrastructure as Code
* Improving infrastructure and setup documentation
* Upgrading Plausible tracking script
* Improving non-interactive publishing workflow documentation
* Upgrading to BAS Metadata Library 0.16.x release, which upstreams administration metadata and test keys
* Private record property in Items changed to public
* Refactoring MAGIC base record preset and including administration metadata profile support
* Updating `release` development task to wrap around `uv version`

### Removed

* Records load development task
* GitLab issues from additional information tab (now in admin tab)
* Administration metadata as a record requirement

## [0.11.0] - 2025-10-24

### Added

* Non-interactive record publishing workflow for integrating with other projects hosted on the central workstations
* Dark mode variant of item summary default thumbnail
* Support for CSV, FPL, GPX and MBTile file distribution options
* Support for custom labels and optional descriptions in distribution options
* Bot protection for item enquiry forms
* Infrastructure diagram and hosting information
* Initial administrative metadata support (GitLab issues and initial access permissions)
* Record utility methods for key values in supplemental information
* Item cross-reference record preset
* Initial admin tab for administrative metadata
* Development task for setting administrative metadata access permissions in records
* Support for MAGIC Products internal use licence

### Fixed

* Refactoring `ItemBase` to work with Records or Record Revisions (previously required RecordRevision's)
* Invalidating cache where a significant number of commits have occurred since the last update
* Preventing licences unknown to catalogue items breaking exports
* Item thumbnail alt text not describing content by associating with abstract via `aria-details`
* Minimum padding for all device sizes where auto centering would give zero margin
* Privacy policy page title

### Changed

* Documentation improvements
* Contextualising items fragment in item summaries for physical map products (sides rather than items)
* Increasing Catalogue specific record requirements to ensure file identifiers are UUIDs
* Catalogue items use binary restricted access control, defaulting to restricted
* Moving dict/list cleaning utils into new records utils package
* Improving distribution record presets
* Updating accessibility statement

## [0.10.0] - 2025-09-20

### Added

* Markdown linting for project documentation
* Dev command for bootstrapping a remote GitLab records repo
* Dedicated Catalogue Record class to enforce Catalogue specific requirements
* Support for dynamically including required related records when exporting records
* Support for partial local cache updates in GitLab store
* Support for parallel local cache creation in GitLab store
* Support for parallel exports in Records exporter
* GitLab store push returns resulting commit ID
* Copyright holders in licence tab
* Catalogue site verification
* e2e accessibility test for back to top link
* e2e responsive design test for primary navigation links
* Additional primary navigation items
* Exporter base class for resources (i.e. that process multiple records)
* Web Accessible Folders (WAF) exporter
* HTML meta tags for application and build information
* Scheduled verification of the production static site contents
* Deployment to BAS central workstations as a custom environment module

### Fixed

* Pre-commit config for Python type checking
* Fixing false positives when checking if records have changed in import task
* Logging in parallel tasks

### Changed

* Replacing public website search prototype to use WordPress REST API
* Paper map distribution option text updated to be less exclusive
* Record and Item test fixtures refactored into a more logical structure
* GitLab store push return type changed to a CommitResults class
* Minor fixes and improvements to dev tasks
* Config classes now support pickling
* Refactoring template rendering and HTML prettifying into base exporter utilities
* Refactoring catalogue item rendering into associated exporter for consistency
* Applying HTML prettifying to all rendered HTML outputs
* Refactoring proto-index into a regular page
* Refactoring PageMetadata into SiteMetadata with additional properties (commit, formatted build time)
* Refactoring exporters to use avoid using Config classes
* Refactoring item aliases exporter to generate HTML content using an element tree
* Refactoring record import task to separate out Zap ⚡️ editor specific processing

### Removed

* Reverting WordPress REST API based replacement of public website search prototype back to static JSON output

## [0.9.1] - 2025-08-22

### Added

* Type checking using Astral Ty

### Changed

* Various fixes from enabling static type checking

## [0.9.0] - 2025-08-22

### Added

* Pickled records in the GitLab store cache for improved performance
* Data Protection Impact Assessment (DPIA)
* Initial support to export select items into the Public Website global search
* Admonition support for tips, warnings in markdown supported record abstracts, etc.
* Initial dark mode styling
* Record Revision support
* Accessibility statement
* Adding file identifier and revision metadata to published S3 objects
* Showing item aliases in additional information section
* Showing a page build/render time in additional information section
* Support for item cross-references in related items section
* Initial support for items a record supersedes in related items section
* Markdown formatting guide
* Validation styles for item contact forms (invalid only)
* Support for ArcGIS Raster (Map) distribution options

### Fixed

* Missing padding on legal pages when viewed on mobile
* Fallback feedback link shown where JavaScript is disabled
* Fallback static sections for distribution options shown where JavaScript is disabled
* Incorrect Sentry DSN
* Inconsistent padding within item tabs
* Accessibility improvements for invalid contact form fields and link underlining

### Changed

* Split GitLab Store into `GitLabStore` and `GitLabLocalCache` for better structure
* Upgraded dependencies
* Improved template composition to reduce repetition
* Refactoring alias and catalogue namespace references into constants
* Improved test records to cover additional property combinations
* Improved item summaries to prevent showing 'None' for an empty summary
* Restricting item related tab to Catalogue items via namespace filtering
* Always underline links on pages for better accessibility given poor colour contrast

### Removed

* Record and item summary classes (except for `ItemCatalogueSummary`) to reduce unnecessary complexity

## [0.8.1] - 2025-07-23

### Added

* Continuous Integration

## [0.8.0] - 2024-07-22

### Added

* Initial reimplementation as *Lantern* based on the
  [BAS Assets Tracking Service v0.7.0 release](https://github.com/antarctica/assets-tracking-service/tree/v0.7.0)

## [0.7.5] - 2024-09-26

### Fixed

* Multiple auth related bugs (token scopes, email claim)
  [#417](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/417)

## [0.7.4] - 2024-09-25

### Fixed

* Updating bas-style-kit-jinja-templates dependency to correct 'back to top' link
  [#152](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/152)
* Esri JS error for missing API key
  [#411](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/411)
* Multiple auth related bugs (token scopes, unauthenticated CSW client requests, token comparison, email claim)
  [#417](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/417)
* CSW Server token scope validation used inverted logic
  [#421](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/421)

### Changed

* Updating bas-metadata-library dependency
  [#408](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/408)
* Moving citation information to data table to make it more visible
  [#375](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/375)
* Replacing Nginx docker service with Python simple server for previewing local static site
  [#412](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/412)
* Migrating to new databases running in new BAS Postgres cluster
  [#391](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/391)
* Disabling Google Analytics in Style Kit templates (as GA version no longer supported)
  [#416](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/416)
* Simplifying config class to a single environment, with options overridden by env vars to remove need for `FLASK_ENV`
  [#314](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/314)
* Replacing Postgres docker service with local Postgres instance
  [#418](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/418)
* Upgrading to Flask 3.x
  [#394](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/394)
* Upgrading project dependencies
  [#419](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/419)
* Reducing required record properties to agreed minimum
  [#274](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/274)

## [0.7.3] - 2024-09-05

### Fixed

* CSW Server `_transaction_type()` did not work for POST requests (no `request_type`)
  [#415](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/415)

## [0.7.2] - 2024-09-05

### Fixed

* CSW Server `_check_auth()` should allow requests without a token where read is allowed to be anonymous
  [#414](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/414)

## [0.7.1] - 2024-08-24

### Fixed

* GitLab CI variable used to set GitLab PyPi registry in Continuous Deployment
  [#404](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/404)

## [0.7.0] - 2024-08-24

### Added

* HTTP route to building single items
  [#358](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/358)
* Continuous Deployment support for IT Ansible development environment
  [#396](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/396)
* Pre-commit hook
  [#398](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/398)
* Infrastructure documentation
  [#400](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/400)

### Fixed

* Temporary workaround added for dynamic extent map added for ADD records
  [#354](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/354)
* Typos in licence templates
  [#379](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/379)
* Enabling Sentry in Python app
  [#385](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/385)
* Re-enabling authentication with upgraded Entra provider
  [#387](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/387)
* Bug with `Item._process_download` modifying distribution dict
  [#361](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/361)

### Changed

* Updating app dependencies
  [#373](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/373)
* Updating bas-metadata-library dependency
  [#401](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/401)
* Running tests and linting when packages change (to ensure stability and detect vulnerable packages)
  [#373](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/373)
* Improving CI config (automatic releases, only running jobs when needed, general refactoring and alignment)
  [#382](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/382)
* Switch from Flake8 and Black to Ruff for linting and code formatting
  [#381](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/381)
* Updating app dependencies (again, inc. major Safety version)
  [#373](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/373)
* Refactoring and updating documentation, particularly for deployments
  [#390](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/390)
* Removing redundant Esri API key config option
  [#392](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/392)
* Building CI container automatically in CI
  [#397](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/397)

### Removed

* Unused `pytest-flask` dependency
  [#389](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/389)

## [0.6.0] - 2022-12-12 [BREAKING!]

### Removed [BREAKING!]

* Static health check endpoint removed (see new dynamic endpoint for an alternative)
  [#282](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/282)

### Changed [BREAKING!]

* Scheme for OGL URL changed from `http` to `https`, records will need to upgrade to this URL to be identified correctly
  [#328](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/328)
* Minimum Python version increased to 3.8.1
  [#289](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/294)
* Minimum Poetry version increased to 1.2.x
  [#312](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/312)

### Added

* Revision tracking for the unpublished CSW catalogue
  [#39](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/39)
* Add Related tab to hold related resources to the main resource
  [#322](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/322)
* 404 error handler route for server side endpoints
  [#319](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/319)
* Dynamic health endpoint indicating basic liveliness and installed package version
  [#282](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/282)
* Flake8 `pyproject.toml` support via `flake8-pyproject`
  [#300](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/300)
* Flake8 comprehensions plugin
  [#259](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/259)
* Flake8 Pep8 naming plugin
  [#260](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/260)
* Documentation on updating minimum Python version
  [#289](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/294)

### Fixed

* Restoring health check for static site
  [#346](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/346)
* Correcting types on generator functions
  [#316](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/316)
* Correcting Esri product names in WMS instructions
  [#327](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/327)
* Suppressing currently unsupported ESRI Living Atlas distribution options from displaying in a broken state
  [#294](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/294)
* Incorrectly committed pyenv `.python-version` file
  [#306](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/306)
* GeoPackage media type in README examples
  [#307](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/307)
* Correcting hostname for staging server CSW endpoints in README instructions
  [#308](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/308)
* Correcting git command in IT deployment README instructions
  [#309](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/309)

### Changed

* Exempting SQLAlchemy insecure URL string casting security vulnerability
  [#344](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/344)
* Exempting AuthLib dependency security vulnerabilities
  [#329](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/329)
* Improving EditorConfig configuration for Terraform and Markdown files
  [#326](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/326)
* PyTest Coverage configuration refactored into `pyproject.toml`
  [#142](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/142)
* Refactoring how CSW requests are evaluated with respect to permission checks
  [#73](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/73)
* Improving documentation
  [#315](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/315)
* Migrating additional PyCSW workarounds to Hazmat module
  [#270](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/270)
* Upgrading project dependencies
  [#289](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/289)
* Improving release issue template
  [#310](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/310)
* Improving doc blocks, code formatting, typos, minor syntax changes and PyCharm inspections
  [#311](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/311)
* Improving Downloads Proxy documentation
  [#293](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/293)

### Removed

* Invalid missing CSW catalogue test which was not being handled by the expected function and therefore misleading
  [#318](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/318)
* Paw API document (migrated to Paw cloud)
  [#313](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/313)

## [0.5.0] - 2022-10-10

### Changed [BREAKING!]

* Migrating to BAS Metadata Library ISO 19115 V3 record configurations
  [#267](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/267)
* Refactoring Collections to use Records, rather than a standalone implementation
  [#171](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/171)
* Switching to new GCMD keywords URL
  [#236](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/236)

### Added

* Support for multiple geographic and temporal extents
  [#249](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/249)
* Support for records with a 'not planned' resource maintenance frequency
  [#182](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/182)
* Updating to BAS Metadata Library 0.9.1
  [#251](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/272)
* Updating to BAS Metadata Library 0.9.0
  [#251](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/251)
* Additional documentation on how to run BAS IT Ansible playbooks for development deployments
  [#213](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/213)
* Additional documentation on how log rotate is used in BAS IT deployments
  [#215](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/215)
* Additional documentation for resetting the Downloads Proxy staging environment
  [#248](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/248)
* Downloads Proxy version 2
  [#242](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/242)
* Note about data currency in WMS usage instructions
  [#233](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/233)

### Fixed

* Updating Poetry install method and location in CI/CD image
  [#269](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/269)
* ensuring any pre-existing auth file is removed when testing sign-out command where an auth file does not yet exist
  [#231](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/231)
* removing experimental watermark style accidentally applied to all catalogue pages
  [#234](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/234)
* documentation inaccuracies and tweaks
  [#232](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/232)
* reducing ambiguity of site build all command
  [#225](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/225)
* ensuring test coverage is always captured in CI
  [#210](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/210)

### Changed

* Updating the URL used to detect Shapefile downloads to IANA value
  [#275](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/275)
* Updating project dependencies
  [#268](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/268)
* Updating Safety linting command in CI
  [#273](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/273)
* Replacing extent map with ESRI ArcGIS JS client and map data
  [#42](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/42)
* Suppressing CSW dependency warnings
  [#224](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/224)
* Upgrading Terraform configuration to 1.0.0
  [#241](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/241)

## [0.4.3] - 2022-03-08

### Changed

* Increasing minimum SQL Alchemy version in requirements file
  [#207](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/207)

### Removed

* Old code used for checking CSW backing database tables exist
  [#208](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/208)

## [0.4.2] - 2022-02-16

### Fixed

* Release process from 0.4.1 release
  [#206](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/206)

## [0.4.1] - 2022-02-16

### Fixed

* Dynamic imports used in vendored PyCSW/OWSlib dependency
  [#204](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/204)

## [0.4.0] - 2022-01-24 [BREAKING!]

### Changed [BREAKING!]

* Re-licensing project under the MIT licence (from the UK Open Government Licence)
  [#188](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/187)

### Added

* Upgraded project dependencies
  [#188](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/188)
* Upgraded to BAS Metadata Library v0.8.0
  [#183](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/183)
* Vendored PyCSW and OWSlib dependencies
  [#193](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/193)
* Flake8 linting
  [#198](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/198)
* Publishing packages to GitLab package registry
  [#203](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/203)

### Fixed

* Items incorrectly required a Spatial Reference System to be set when exporting as records
  [#157](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/157)
* URLs for NVS vocabularies which were set incorrectly in records
  [#175](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/175)
* Test failures related to dependency changes and paths to test resources
  [#197](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/197)
* Test warnings related to deprecated `importlib_resources` methods
  [#199](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/199)

### Changed

* Simplifying and CI/CD workflow
  [#189](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/189)
  [#196](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/196)
* Vendoring PyCSW and OWSlib dependencies within Hazmat module
  [#193](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/193)
* Restructuring package to use `src` directory
  [#195](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/195)
* Switching to Poetry based development environment
  [#195](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/195)

### Removed

* Record seeding support (in favour of importing existing records)
  [#128](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/128)
* Podman and Nomad deployment options
  [#202](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/202)

## [0.3.0] - 2021-07-02

### Added

* Support for PNG, JPEG and PDF transfer option formats
  [#155](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/155)
* Support for Open Government Licence (OGL)
  [#151](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/151)
* Markdown support for item citations
  [#153](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/153)
* Minimal support for product records
  [#156](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/127)
* Alert that JavaScript is required in item pages to enable tabs to work
  [#127](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/127)
* Python dependencies updated, inc. PyCSW to 2.6.0
  [#130](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/130)
* Poetry updated to 1.1.0
  [#131](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/131)

### Fixed

* Reference to item ID in item JS script
  [#162](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/162)
* Items using an invalid item bounding box geometry
  [#154](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/154)
* Items incorrectly used 3031 projection for all bounding boxes
  [#161](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/161)
* Items incorrectly required a revision date to be set in records
  [#118](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/118)
* Items incorrectly required a Spatial Reference System to be set in records
  [#157](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/157)
* Items incorrectly required a collection to be set in records
  [#119](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/119)
* Items incorrectly required transfer options to be set in records
  [#120](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/120)
* Items incorrectly required a lineage to be set in records
  [#135](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/135)
* Invalid contact/feedback form submissions when JavaScript is not used for form submission
  [#123](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/123)
* Incorrect use of temporal extent start from record as both temporal extent start and end in item class
  [#129](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/129)
* Missing PostGIS extension will trigger an exception when setting up a CSW catalogue
  [#132](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/132)
* Broken dependencies in newer Alpine image
  [#158](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/158)

### Changed

* Extent map is only shown when the extent tab is selected for an item
  [#164](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/164)
* Updating copyright year
  [#163](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/163)
* README improvements
  [#163](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/163)

### Removed

* Publisher from item and collection page templates, as this would always be the same value
  [#125](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/125)

## [0.2.4] - 2020-12-04

### Added

* Documentation on database sync between staging and production databases for testing
  [#44](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/44)
* API usage documentation
  [#60](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/60)
* Adding IT setup/deployment instructions
  [#44](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/44)

### Fixed

* Missing sub-antarctic bounding geometry
  [#114](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/114)
* Reference to S3 bucket environment variable in config class
  [#113](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/113)
* `site copy-assets` command compatibility with Python 3.6 to delete files recursively
  [#112](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/112)
* Removing unavailable/misleading configuration options from Podman environment file template
  [#111](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/111)
* HTTP exceptions in CSW client calls were not correctly re-raised for error handling
  [#110](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/110)
* Fixing Black code formatting
  [#109](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/109)
* Adding missing label for outdated items in item template
  [#107](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/107)
* Incorrect name of CLI in command reference documentation
  [#103](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/103)
* Using `release` instead of `review` images reference in Podman wrapper script
  [#76](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/76)
* Enabling Sentry in production environments
  [#74](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/74)

### Changed

* Using `api.bas.ac.uk` endpoints in Podman environment configuration
  [#60](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/60)

## [0.2.3] - 2020-09-15

### Fixed

* Removing hardcoded location for static site assets
  [#97](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/97)

## [0.2.2] - 2020-09-14

### Fixed

* Collections file is no longer inadvertently modified on class initialisation
  [#95](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/95)

### Changed

* Working around absolute dates in test records 'expiring' and giving different test results (needs permanent fix)
  [#96](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/-/issues/96)

## [0.2.1] - 2020-08-26

### Fixed

* PyCSW patching (incorrectly targeted Python 3.8 rather 3.6)
  [#72](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/72)

## [0.2.0] - 2020-08-26

### Changed [BREAKING!]

* Updating application configuration options, including reducing the options that can be set at runtime
  [#14](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/14)
* Removing entrypoint/`manage.py` in favour of `FLASK_APP` environment variable
  [#47](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/47)

### Added

* Support for multiple collections
  [#53](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/53)
* The order of items in collections can be defined
  [#65](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/65)
* Records and collections can now be managed in bulk, rather than individually (e.g. export all records at once)
  [#52](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/52)
  [#49](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/49)
* Improved data licence summary for CC 4.0 (warranties and disclaimers)
  [#24](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/24)
* Markdown can now be used for item titles, abstracts and lineage statements
  [#55](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/55)
* WMS instructions panel is now highlighted when opened
  [#41](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/41)
* User conformation added when publishing the static site
  [#43](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/43)
* BAS Nagios instance trusted to use CSW catalogues for monitoring
  [#70](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/70)
* Support for setting the logging level at runtime
  [#25](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/25)
* Lists of information shown using tables in CLI commands
  [#23](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/23)
* Documentation guides for adding/updating collections/records and assigning application permissions
  [#33](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/33)
* Docker image tag expiration policy
  [#12](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/12)
* Review apps using Nomad
  [#11](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/11)
* Additional developer documentation
  [#8](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/8)
* Support for Markdown in feedback and item contact forms
  [#7](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/7)
* Azure AD app registrations as Terraform resources
  [#3](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/3)

### Fixed

* Incorrect environment variable reference for CSW endpoints
  [#5](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/5)
* Documenting workaround for initialising PyCSW tables
  [#6](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/6)

### Changed

* Fundamental application refactoring, creating new `classes`, `commands`, `csw` and `hazmat` modules
  [#15](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/15)
* Publishing application packages via PyPi
  [#71](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/71)
* Updating project documentation inc. CLI reference
  [#33](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/33)
* Various PyCharm configuration changes (run/debug configurations etc.)
  [#15](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/15)
* Switching to refactored/externalised Python version parsing script
  [#12](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/12)
* Improvements to Continuous Integration/Deployment pipeline
  [#12](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/12)
* Updating Python dependencies via Poetry
  [#9](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/9)
* Downgrading to Python 3.6 for compatibility with BAS IT
  [#72](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/72)
* Poetry update removed from Dockerfile and made a manual action
  [#9](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/9)
* Updating to Terraform 0.12.x, requiring syntax changes mainly for interpolation
  [#3](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/3)
* Switching to a Terraform Docker image that includes the Azure CLI
  [#3](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/3)
* Switching to NERC tenancy for OAuth authentication/authorisation
  [#4](https://gitlab.data.bas.ac.uk/MAGIC/add-metadata-toolbox/issues/4)

## [0.1.1] - 2020-06-02

### Fixed

* Amending `parse_version.py` packaging script to prevent pre-calculated version strings being broken if fed back in

## [0.1.0] - 2020-06-02

### Added

* Initial version as per [MAGIC/add#141](https://gitlab.data.bas.ac.uk/MAGIC/add/issues/141)
<!-- pyml enable no-duplicate-heading,no-duplicate-header -->
