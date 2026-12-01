# Lantern - Usage

> [!NOTE]
> These workflows and commands are not intended for use by end-users, see the [Access](/docs/access.md) documentation.

## Setup

- ensure you have a working [Local Development Environment](/docs/dev.md#local-development-environment) available with
  a valid [Configuration](/docs/config.md#config-options), including access tokens

> [!TIP]
> Run the [`config-check`](/docs/supplemental/proto-cli-reference.md#config-check) to validate the current
> configuration at a basic level.

## Logging

Log messages at or above the *warning* level are written to `stderr` by default. The logging level can be changed via
the `LOG_LEVEL` [Config Option](/docs/config.md#config-options), set to a valid Python logging level, typically *info*.

## Workstation module

An installation of this project is available on the BAS central workstations for other projects to manage and/or
publish records.

<!-- pyml disable md028 -->
> [!IMPORTANT]
> This installation is restricted to MAGIC staff.

> [!NOTE]
> This is a preview feature intended for running the
> [Non-Interactive Publishing Workflow](#non-interactive-publishing-workflow) only.
>
> It cannot be used for workflows or tasks that require [Development Tasks](/docs/dev.md#development-tasks).
<!-- pyml enable md028 -->

To use this installation:

- ensure [MAGIC environment modules 🛡️](https://gitlab.data.bas.ac.uk/MAGIC/dev-docs/-/blob/main/service-magic-env-modules.md#usage)
   are included in your module search path
- load the `lantern` module with `module load lantern`

> [!TIP]
> This will load the latest stable [Release](/README.md#releases).
>
> To load a preview of the next release (built from `main`), run `module load lantern/0.0.0.STAGING` instead.

## Creating records

To create records:

- from scratch:
  - see [MAGIC metadata guidance](https://gist.github.com/felnne/d18cceab0fd87acaf2cd482ba3ee5d62)
- by cloning an existing record:
  - run the [`clone-record`](/docs/supplemental/proto-cli-reference.md#clone-record) command
- superseding an existing record:
  - if the successor record has been made already using Zap ⚡:
    - run the [`zap-records`](/docs/supplemental/proto-cli-reference.md#zap-records) command
  - otherwise:
    - run the [`clone-record`](/docs/supplemental/proto-cli-reference.md#clone-record) command
    - then update the cloned record as needed (edition, etc.)
  - run the [`supersede-record`](/docs/supplemental/proto-cli-reference.md#supersede-record) command

Then follow a [Publishing Workflow](#publishing-workflows).

> [!CAUTION]
> The catalogue does not enforce metadata access permissions. They will always evaluate to open access (unrestricted).

### Uploading record thumbnails

To upload an 'overview' thumbnail and include in a resource:

- copy a source image to the `artefacts/` directory (by default/convention)
- run the [`upload-thumbnail`](/docs/supplemental/proto-cli-reference.md#check-artefacts) command

Then follow a [Publishing Workflow](#publishing-workflows).

To upload an 'overview-agol' thumbnail to include in a resource and in a linked [ArcGIS Item](#updating-arcgis-items):

- manually upload the source image to the relevant location within the BAS CDN AWS S3 bucket
- run `sha1sum` to generate a hash for the original image
- add a new `graphic_overviews` item to the record {1}
- [Sync](#updating-arcgis-items) the record with the relevant ArcGIS item
- run the [`esri-thumbnail`](/docs/supplemental/proto-cli-reference.md#esri-thumbnail) command to get thumbnail details
- run the [`select-records`](/docs/supplemental/proto-cli-reference.md#select-records) command to re-select the record
- manually update the graphic overview item `href` to include the `sha1Agol` value as a query parameter, based on the
  `sha1` parameter from thumbnail details {2}
- [Publish](#publishing-workflows) or [Import](#importing-records) the source catalogue record

{1}

```json
{
"identifier": "overview-agol",
"href": "https://cdn.web.bas.ac.uk/add-catalogue/0.0.0/img/items/.../overview-agol.png?sha1=123",
"description": "General overview of resource formatted for ArcGIS Online",
"mime_type": "image/png"
}
```

{2}

Where `esri-thumbnail` returns a URL, such as
`https://www.arcgis.com/sharing/rest/content/items/.../info/thumbnail/ago_downloaded.png?sha1=abc&w=400`, update the
graphic overview to:

```json
{
"identifier": "overview-agol",
"href": "https://cdn.web.bas.ac.uk/add-catalogue/0.0.0/img/items/.../overview-agol.png?sha1=123&sha1Agol=abc",
"description": "General overview of resource formatted for ArcGIS Online",
"mime_type": "image/png"
}
```

### Depositing record artefacts

To deposit file artefacts in the [MAGIC Resource Distribution 🛡️](https://gitlab.data.bas.ac.uk/MAGIC/resource-distribution)
service for adding as a resource distribution option:

- copy file artefacts to the `artefacts/` directory (by default/convention)
- optionally, run the [`check-artefacts`](/docs/supplemental/proto-cli-reference.md#check-artefacts) command
- run the [`deposit-artefacts`](/docs/supplemental/proto-cli-reference.md#deposit-artefacts) command

Then follow a [Publishing Workflow](#publishing-workflows).

<!-- pyml disable md028 -->
> [!NOTE]
> Resource access permissions are limited to well-known presets from the MAGIC Access Permissions Framework.

> [!NOTE]
> Depositing a file with the same contents under a different name (and/or parent resource) as an existing deposit will
> fail - as artefacts MUST have unique artefact IDs (globally), which are based on file checksums (contents).

> [!WARNING]
> Do not use full stops in file names as they will be treated as part of the file extension, which are used to
> determine whether a file is a supported format or not. Unsupported files cannot be deposited.
>
> E.g.: `X_2026_v2.2.jpg` will be treated as an unrecognised `.2.jpg` file format. Use `X_2026_v2_2.jpg` or similar
> instead.
<!-- pyml enable md028 -->

## Updating records

To update existing records:

- run the [`select-records`](/docs/supplemental/proto-cli-reference.md#select-records) command
- to replace a record with a successor:
  - run the [`supersede-record`](/docs/supplemental/proto-cli-reference.md#supersede-record) command
- to mark a record as deprecated (without a successor):
  - run the [`deprecate-record`](/docs/supplemental/proto-cli-reference.md#deprecate-record) command
- to mark a record as retired and no longer available:
  - run the [`retire-record`](/docs/supplemental/proto-cli-reference.md#retire-record) command
- to include an Esri ArcGIS Online item as a distribution option:
  - run the [`esri-record`](/docs/supplemental/proto-cli-reference.md#esri-record) command
- to set access permissions:
  - run the [`restrict-records`](/docs/supplemental/proto-cli-reference.md#restrict-record) command
- to add records to collections
  - select child records and include aggregations to parent collections
  - run the [`append-collections`](/docs/supplemental/proto-cli-reference.md#append-collections) command

Then follow a [Publishing Workflow](#publishing-workflows).

> [!CAUTION]
> The catalogue does not enforce metadata access permissions. They will always evaluate to open access (unrestricted).

### Replacing record thumbnails

> [!NOTE]
> This is an advanced topic.

To replace a thumbnail for an existing resource:

- follow the [Thumbnail Upload](#uploading-record-thumbnails) steps which will overwrite any existing thumbnail

> [!NOTE]
> Images are always uploaded as `overview.jpg` (converted from PNG if needed) so will always overwrite existing files.

Then follow a [Publishing Workflow](#publishing-workflows).

### Replacing record artefacts

> [!NOTE]
> This is an advanced topic.

To replace file artefacts included in an existing resource:

- replace the artefact in the relevant data access system
- replace the relevant distribution as per the [Update](#updating-records) workflow:
  - ensure the transfer option URL is set correctly (if renamed etc.)
- [Update](#updating-records) the record

## Previewing records

To preview new and updated records before importing them:

- copy record configurations as JSON files to the `import/` directory (by default/convention)
- run the [`preview-records`](/docs/supplemental/proto-cli-reference.md#preview-records) command
- run the [`serve`](/docs/dev.md#development-tasks) development task to view records as items

> [!TIP]
> To view [Administration Metadata](/docs/libraries.md#record-administration-metadata) for a record at the command
> line, use the [`admin-record`](/docs/supplemental/proto-cli-reference.md#admin-record) command instead.

## Publishing workflows

### Interactive publishing workflow

To import, build and check sets of [Manually Authored](#creating-records) records via a changeset:

- run the [Testing](#interactive-publishing-workflow-testing) publishing workflow, creating a changeset
- when approved, run the [Live](#interactive-publishing-workflow-live) publishing workflow
- if applicable, update any [ArcGIS Items](#updating-arcgis-items) based on any related published records

> [!NOTE]
> This workflow is intended for routine, manual, record publishing. This will not fit all use-cases and requires an
> associated GitLab issue.
>
> To publish records automatically, use the
> [Non-interactive Workflow](#non-interactive-publishing-workflow) instead.
>
> For other use-cases, chain together individual record [Commands](/docs/supplemental/proto-cli-reference.md).

#### Interactive publishing workflow (testing)

To publish records in the testing catalogue:

- ensure a suitable GitLab issue exists to track publishing the records {1}
- ensure `*.json` record configs exist in the `import/` directory (by default/convention)
  - see [Create Records](#creating-records) if needed
- run the [`workflow-testing`](/docs/supplemental/proto-cli-reference.md#workflow-testing) command
- repeat this process (using the [`select-records`](/docs/supplemental/proto-cli-reference.md#select-records) command),
   until the record author is happy to publish live (signified by approving the merge request for the related changeset)

> [!NOTE]
> The Lantern GitLab bot user MUST have reporter permissions or greater within the project containing the relevant
> GitLab issue. Project memberships SHOULD be defined using
> [Infrastructure as Code](/docs/infrastructure.md#infrastructure-as-code).

{1}

For example, a Helpdesk issue may exist to track the request for a product, which is then set as a GitLab issue within
its metadata record to provide context. When ready for publishing, a separate Mapping Coordination issue may be created.

In this case, the Mapping Coordination issue SHOULD be used in this workflow (as an '< OTHER >' value), *not* the
Helpdesk issue recorded in the record.

#### Interactive publishing workflow (live)

To publish records in the live catalogue:

- ensure records have been published to the [Testing Site](#interactive-publishing-workflow-testing)
- ensure the record author has approved the merge request for the changeset to be published
- ensure the merge request is not a draft
- run the [`workflow-live`](/docs/supplemental/proto-cli-reference.md#workflow-live) command

### Non-interactive publishing workflow

To import and build sets of record configurations updated automatically by other projects,
use the [Non-Interactive Publishing](/docs/supplemental/non-interactive-publishing.md) workflow.

> [!NOTE]
> This workflow is intended for routine updates to records managed by automated systems.
>
> To publish ad-hoc, manually authored, records, use the
> [Interactive Workflow](#interactive-publishing-workflow) instead.
>
> For other use-cases, chain together individual record [Commands](/docs/supplemental/proto-cli-reference.md).

This workflow:

- parses, validates and filters records from the given input path
  - only valid records that have changed are processed
  - changes are determined by comparing a SHA1 hash of the record content against the remote records store
- if needed, creates a new branch, and associated merge request, in the remote records store
- commits records to this branch
- publishes non-global, untrusted and trusted content from [Outputs](/docs/architecture.md#outputs)
- if set, calls a [Webhook](/docs/supplemental/non-interactive-publishing.md#webhook) with workflow output

<!-- pyml disable md028 -->
> [!TIP]
> The workflow will automatically recreate the configured branch and relevant merge request if needed.
>
> This merge request MAY be merged into the default branch to prevent drift but this is out of scope for this workflow.

> [!NOTE]
> This workflow does not run checks for published records.
>
> When merged, records will be checked via [Periodic Site Checks](/docs/monitoring.md#scheduled-checks).

> [!WARNING]
> Where records are updated frequently, the merge request SHOULD be squashed.
<!-- pyml enable md028 -->

## Importing records

> [!NOTE]
> This is an advanced topic, intended for when [Publishing Workflows](#publishing-workflows) are unsuitable.

To directly import a set of new and updated records:

- copy record configurations as JSON files to the `import/` directory (by default/convention)
- if needed, run the [`zap-records`](/docs/supplemental/proto-cli-reference.md#zap-records) command
- run the [`import-records`](/docs/supplemental/proto-cli-reference.md#import-records) command
- manually create a merge request for the changeset branch in the [Records Repository](/docs/infrastructure.md#gitlab)
- appropriately review the imported records and merge the changes into `main` when acceptable
- if applicable, update any [ArcGIS Items](#updating-arcgis-items) based on any related imported records

> [!WARNING]
> All records in the specified directory will be committed together. Consider importing unrelated changes separately.

## Building static site

> [!NOTE]
> This is an advanced topic, intended for when [Publishing Workflows](#publishing-workflows) are unsuitable.

To build the catalogue static site:

- run the [`build-records`](/docs/supplemental/proto-cli-reference.md#build-records) command

## Checking static site

> [!NOTE]
> This is an advanced topic, intended for when [Publishing Workflows](#publishing-workflows) are unsuitable.

To [Check](/docs/monitoring.md#site-checks) the catalogue static site:

- run the [`check-records`](/docs/supplemental/proto-cli-reference.md#check-records) command

## Upgrading records

> [!NOTE]
> This is an advanced topic.

To update records in bulk (e.g. to a new profile version, or to adopt new conventions, etc.):

- create or update an `upgrade-records` [Development Task](/docs/dev.md#record-upgrade-tasks)
- run the [`upgrade-records`](/docs/supplemental/proto-cli-reference.md#upgrade-records) command to begin an upgrade
- repeat the `upgrade-records` command to progressively upgrade records
- store the upgrade report for future reference
- [Import](#importing-records) upgraded records directly

> [!TIP]
> The upgrade directory SHOULD be tracked in a local Git repo to easily compare and rollback changes.

## Deleting records

> [!CAUTION]
> This is an advanced topic which MUST be used as a last resort.
>
> Records SHOULD be kept (but updated with an appropriate progress code) even if information is no longer available.

Deleting records requires manually removing data from each [Store](/docs/architecture.md#stores) and
[Exported](/docs/exporters.md) site content:

- create an issue in a relevant project documenting why records are being deleted
- for the [GitLab Store](/docs/stores.md#gitlab-store):
  - from the [GitLab Records Repository](/docs/infrastructure.md#gitlab), create a branch
  - delete the relevant record files, plus any parent directories if now empty and commit changes
  - create a merge request against `main`, review, and merge if as expected
- for the [Algolia Store](/docs/stores.md#algolia-store):
  - from the [Algolia dashboard](/docs/infrastructure.md#algolia), go to the records index
  - using the index search, delete the relevant record objects
- rebuild the [Static Website](#building-static-site) (for at least one record) to refresh [Outputs](/docs/outputs.md)
  containing all records
- for the live and testing sites:
  - from the AWS console or CLI, delete any generated outputs for deleted records

## Updating ArcGIS items

To apply properties from a record to an item in ArcGIS Online, and create an association between a record and item:

- [Publish](#publishing-workflows) or [Import](#importing-records) the source catalogue record
- run the [`esri-item`](/docs/supplemental/proto-cli-reference.md#esri-item) command

## Updating search index

> [!NOTE]
> This is an advanced topic.

To refresh the contents of the Algolia index used for [Site Search](/docs/site.md#search):

- run the [`search-reindex`](/docs/supplemental/proto-cli-reference.md#reindex-search) command

To update the settings for this index:

- run the [`search-configure`](/docs/supplemental/proto-cli-reference.md#configure-search) command

## Rotating access tokens

See [Infrastructure](/docs/infrastructure.md#rotating-tokens) documentation.
